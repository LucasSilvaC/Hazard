package main

import (
	"context"
	"encoding/json"
	"errors"
	"time"

	"github.com/jackc/pgx/v5"
)

const (
	selectAnalysisProfilesSQL = `
		SELECT profile_id, max_attempts, lease_seconds, retry_delay_seconds
		FROM analysis_profiles
		ORDER BY profile_id ASC`

	selectIncidentsSQL = `
		WITH incident_rows AS (
			SELECT
				r.report_id,
				r.acn,
				COALESCE(ns.narrative_count, 0) AS narrative_count,
				COALESCE(ns.latest_narrative_version, '') AS latest_narrative_version,
				lj.job_id::text AS latest_job_id,
				lj.state AS latest_job_state,
				lj.profile_id AS latest_profile_id,
				la.analysis_version::text AS latest_analysis_version,
				la.analysis_status AS latest_analysis_status,
				la.classification_label AS latest_classification_label,
				COALESCE(rv.review_count, 0) AS review_count,
				rv.latest_review_decision AS latest_review_decision,
				GREATEST(lj.updated_at, la.created_at, rv.latest_review_at) AS updated_at
			FROM reports r
			LEFT JOIN LATERAL (
				SELECT
					COUNT(*)::int AS narrative_count,
					MAX(n.narrative_version) AS latest_narrative_version
				FROM narratives n
				WHERE n.report_id = r.report_id
			) ns ON true
			LEFT JOIN LATERAL (
				SELECT j.job_id, j.state, j.profile_id, j.updated_at
				FROM jobs j
				WHERE j.report_id = r.report_id
				ORDER BY j.created_at DESC, j.job_id DESC
				LIMIT 1
			) lj ON true
			LEFT JOIN LATERAL (
				SELECT
					a.analysis_version,
					a.created_at,
					a.result ->> 'status' AS analysis_status,
					a.result #>> '{published,classification,label}' AS classification_label
				FROM analyses a
				JOIN jobs j ON j.job_id = a.job_id
				WHERE j.report_id = r.report_id
				  AND j.analysis_version = a.analysis_version
				  AND j.state = 'succeeded'
				ORDER BY a.created_at DESC, a.analysis_version DESC
				LIMIT 1
			) la ON true
			LEFT JOIN LATERAL (
				SELECT
					COUNT(*)::int AS review_count,
					(ARRAY_AGG(hr.decision ORDER BY hr.created_at DESC, hr.review_id DESC))[1] AS latest_review_decision,
					MAX(hr.created_at) AS latest_review_at
				FROM human_reviews hr
				WHERE hr.analysis_version = la.analysis_version
			) rv ON true
		),
		filtered AS (
			SELECT *
			FROM incident_rows
			WHERE ($1 = '' OR strpos(lower(report_id), lower($1)) > 0 OR strpos(lower(acn), lower($1)) > 0)
			  AND ($2 = '' OR latest_job_state = $2)
			  AND (
				  $3 = ''
				  OR ($3 = 'none' AND latest_analysis_status IS NULL)
				  OR ($3 <> 'none' AND latest_analysis_status = $3)
			  )
			  AND (
				  $4 = ''
				  OR $4 = 'all'
				  OR ($4 = 'pending' AND latest_analysis_version IS NOT NULL AND review_count = 0)
				  OR ($4 = 'reviewed' AND review_count > 0)
			  )
		)
		SELECT
			report_id,
			acn,
			narrative_count,
			latest_narrative_version,
			latest_job_id,
			latest_job_state,
			latest_profile_id,
			latest_analysis_version,
			latest_analysis_status,
			latest_classification_label,
			review_count,
			latest_review_decision,
			updated_at,
			COUNT(*) OVER()::int AS total_count
		FROM filtered
		ORDER BY updated_at DESC NULLS LAST, report_id ASC
		LIMIT $5`

	selectReportByIDSQL = `
		SELECT report_id, acn
		FROM reports
		WHERE report_id = $1`

	selectIncidentNarrativesSQL = `
		SELECT report_id, narrative_version, source_revision, group_id, narrative_sha256, narrative
		FROM narratives
		WHERE report_id = $1
		ORDER BY narrative_version DESC`

	selectIncidentJobsSQL = `
		SELECT
			j.job_id::text, j.report_id, j.narrative_version, j.profile_id, j.state,
			j.attempt_count, j.created_at, j.updated_at, j.available_at,
			j.lease_expires_at, j.last_error, j.analysis_version::text, p.max_attempts
		FROM jobs j
		JOIN analysis_profiles p ON p.profile_id = j.profile_id
		WHERE j.report_id = $1
		ORDER BY j.created_at DESC, j.job_id DESC`

	selectIncidentAnalysesSQL = `
		SELECT
			a.job_id::text,
			a.analysis_version::text,
			j.narrative_version,
			j.profile_id,
			a.created_at,
			a.result::text
		FROM analyses a
		JOIN jobs j ON j.job_id = a.job_id
		WHERE j.report_id = $1
		  AND j.analysis_version = a.analysis_version
		  AND j.state = 'succeeded'
		ORDER BY a.created_at DESC, a.analysis_version DESC`

	selectIncidentReviewsSQL = `
		SELECT
			hr.review_id::text,
			j.report_id,
			hr.analysis_version::text,
			hr.decision,
			hr.corrected_label,
			hr.justification,
			hr.reviewer_id,
			hr.created_at
		FROM human_reviews hr
		JOIN analyses a ON a.analysis_version = hr.analysis_version
		JOIN jobs j ON j.job_id = a.job_id
		WHERE j.report_id = $1
		  AND j.analysis_version = a.analysis_version
		  AND j.state = 'succeeded'
		ORDER BY hr.created_at DESC, hr.review_id DESC`

	selectReviewQueueSQL = `
		WITH queue_rows AS (
			SELECT
				j.report_id,
				r.acn,
				j.narrative_version,
				j.profile_id,
				a.job_id::text AS job_id,
				a.analysis_version::text AS analysis_version,
				a.result ->> 'status' AS analysis_status,
				a.result #>> '{published,classification,label}' AS classification_label,
				COALESCE(a.result -> 'review_reasons', '[]'::jsonb)::text AS review_reasons_json,
				left(btrim(n.narrative), 240) AS narrative_excerpt,
				a.created_at,
				COALESCE(rv.review_count, 0) AS review_count,
				lr.review_id::text AS latest_review_id,
				lr.decision AS latest_review_decision,
				lr.corrected_label AS latest_review_corrected_label,
				lr.justification AS latest_review_justification,
				lr.reviewer_id AS latest_review_reviewer_id,
				lr.created_at AS latest_review_created_at
			FROM analyses a
			JOIN jobs j ON j.job_id = a.job_id
			JOIN reports r ON r.report_id = j.report_id
			JOIN narratives n ON n.report_id = j.report_id AND n.narrative_version = j.narrative_version
			LEFT JOIN LATERAL (
				SELECT COUNT(*)::int AS review_count
				FROM human_reviews hr
				WHERE hr.analysis_version = a.analysis_version
			) rv ON true
			LEFT JOIN LATERAL (
				SELECT
					hr.review_id,
					hr.decision,
					hr.corrected_label,
					hr.justification,
					hr.reviewer_id,
					hr.created_at
				FROM human_reviews hr
				WHERE hr.analysis_version = a.analysis_version
				ORDER BY hr.created_at DESC, hr.review_id DESC
				LIMIT 1
			) lr ON true
			WHERE j.analysis_version = a.analysis_version
			  AND j.state = 'succeeded'
		),
		filtered AS (
			SELECT *
			FROM queue_rows
			WHERE (
				($1 = 'pending' AND review_count = 0)
				OR ($1 = 'reviewed' AND review_count > 0)
				OR ($1 = 'all')
			)
		)
		SELECT
			report_id,
			acn,
			narrative_version,
			profile_id,
			job_id,
			analysis_version,
			analysis_status,
			classification_label,
			review_reasons_json,
			narrative_excerpt,
			created_at,
			review_count,
			latest_review_id,
			latest_review_decision,
			latest_review_corrected_label,
			latest_review_justification,
			latest_review_reviewer_id,
			latest_review_created_at,
			COUNT(*) OVER()::int AS total_count
		FROM filtered
		ORDER BY
			CASE
				WHEN $1 = 'reviewed' THEN 0
				WHEN review_count = 0 AND analysis_status = 'review_required' THEN 0
				WHEN review_count = 0 THEN 1
				ELSE 2
			END ASC,
			CASE WHEN $1 = 'reviewed' THEN latest_review_created_at ELSE NULL END DESC NULLS LAST,
			created_at DESC,
			analysis_version DESC
		LIMIT $2 OFFSET $3`
)

func (s *postgresStore) ListAnalysisProfiles(ctx context.Context) ([]analysisProfile, error) {
	rows, err := s.pool.Query(ctx, selectAnalysisProfilesSQL)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	profiles := make([]analysisProfile, 0)
	for rows.Next() {
		var profile analysisProfile
		err := rows.Scan(
			&profile.ProfileID,
			&profile.MaxAttempts,
			&profile.LeaseSeconds,
			&profile.RetryDelaySeconds,
		)
		if err != nil {
			return nil, err
		}
		profiles = append(profiles, profile)
	}
	return profiles, rows.Err()
}

func (s *postgresStore) ListIncidents(ctx context.Context, filter incidentFilter) (incidentList, error) {
	rows, err := s.pool.Query(
		ctx,
		selectIncidentsSQL,
		filter.Query,
		filter.JobState,
		filter.AnalysisStatus,
		filter.ReviewState,
		filter.Limit,
	)
	if err != nil {
		return incidentList{}, err
	}
	defer rows.Close()

	items := make([]incidentSummary, 0)
	total := 0
	for rows.Next() {
		var item incidentSummary
		var rowTotal int
		err := rows.Scan(
			&item.ReportID,
			&item.ACN,
			&item.NarrativeCount,
			&item.LatestNarrativeVersion,
			&item.LatestJobID,
			&item.LatestJobState,
			&item.LatestProfileID,
			&item.LatestAnalysisVersion,
			&item.LatestAnalysisStatus,
			&item.LatestClassificationLabel,
			&item.ReviewCount,
			&item.LatestReviewDecision,
			&item.UpdatedAt,
			&rowTotal,
		)
		if err != nil {
			return incidentList{}, err
		}
		total = rowTotal
		items = append(items, item)
	}
	if err := rows.Err(); err != nil {
		return incidentList{}, err
	}
	return incidentList{Items: items, Total: total}, nil
}

func (s *postgresStore) GetIncident(ctx context.Context, reportID string) (incidentDetail, error) {
	tx, err := s.pool.BeginTx(ctx, pgx.TxOptions{AccessMode: pgx.ReadOnly})
	if err != nil {
		return incidentDetail{}, err
	}
	defer tx.Rollback(ctx)

	var detail incidentDetail
	err = tx.QueryRow(ctx, selectReportByIDSQL, reportID).Scan(&detail.ReportID, &detail.ACN)
	if errors.Is(err, pgx.ErrNoRows) {
		return incidentDetail{}, ErrNotFound
	}
	if err != nil {
		return incidentDetail{}, err
	}

	detail.Narratives, err = queryIncidentNarratives(ctx, tx, reportID)
	if err != nil {
		return incidentDetail{}, err
	}
	detail.Jobs, err = queryIncidentJobs(ctx, tx, reportID)
	if err != nil {
		return incidentDetail{}, err
	}
	detail.Analyses, err = queryIncidentAnalyses(ctx, tx, reportID)
	if err != nil {
		return incidentDetail{}, err
	}
	if err := attachIncidentReviews(ctx, tx, reportID, detail.Analyses); err != nil {
		return incidentDetail{}, err
	}
	if err := tx.Commit(ctx); err != nil {
		return incidentDetail{}, err
	}
	return detail, nil
}

func (s *postgresStore) ListReviewQueue(ctx context.Context, filter reviewQueueFilter) (reviewQueueList, error) {
	rows, err := s.pool.Query(ctx, selectReviewQueueSQL, filter.Status, filter.Limit, filter.Offset)
	if err != nil {
		return reviewQueueList{}, err
	}
	defer rows.Close()

	items := make([]reviewQueueItem, 0)
	total := 0
	for rows.Next() {
		item, rowTotal, err := scanReviewQueueItem(rows)
		if err != nil {
			return reviewQueueList{}, err
		}
		total = rowTotal
		items = append(items, item)
	}
	if err := rows.Err(); err != nil {
		return reviewQueueList{}, err
	}
	if len(items) == 0 && filter.Offset > 0 {
		// The window count travels with the rows, so a page past the end carries no total.
		first, err := s.ListReviewQueue(ctx, reviewQueueFilter{Status: filter.Status, Limit: 1})
		if err != nil {
			return reviewQueueList{}, err
		}
		total = first.Total
	}
	return reviewQueueList{Items: items, Total: total}, nil
}

func queryIncidentNarratives(ctx context.Context, tx pgx.Tx, reportID string) ([]narrativeDetail, error) {
	rows, err := tx.Query(ctx, selectIncidentNarrativesSQL, reportID)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	narratives := make([]narrativeDetail, 0)
	for rows.Next() {
		var item narrativeDetail
		err := rows.Scan(
			&item.ReportID,
			&item.NarrativeVersion,
			&item.SourceRevision,
			&item.GroupID,
			&item.NarrativeSHA256,
			&item.Narrative,
		)
		if err != nil {
			return nil, err
		}
		narratives = append(narratives, item)
	}
	return narratives, rows.Err()
}

func queryIncidentJobs(ctx context.Context, tx pgx.Tx, reportID string) ([]job, error) {
	rows, err := tx.Query(ctx, selectIncidentJobsSQL, reportID)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	jobs := make([]job, 0)
	for rows.Next() {
		var item job
		if err := scanJob(rows, &item); err != nil {
			return nil, err
		}
		jobs = append(jobs, item)
	}
	return jobs, rows.Err()
}

func queryIncidentAnalyses(ctx context.Context, tx pgx.Tx, reportID string) ([]publishedAnalysisDetail, error) {
	rows, err := tx.Query(ctx, selectIncidentAnalysesSQL, reportID)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	analyses := make([]publishedAnalysisDetail, 0)
	for rows.Next() {
		var item publishedAnalysisDetail
		err := rows.Scan(
			&item.JobID,
			&item.AnalysisVersion,
			&item.NarrativeVersion,
			&item.ProfileID,
			&item.CreatedAt,
			&item.Result,
		)
		if err != nil {
			return nil, err
		}
		item.Reviews = make([]humanReview, 0)
		analyses = append(analyses, item)
	}
	return analyses, rows.Err()
}

func attachIncidentReviews(ctx context.Context, tx pgx.Tx, reportID string, analyses []publishedAnalysisDetail) error {
	if len(analyses) == 0 {
		return nil
	}
	indexByVersion := make(map[string]int, len(analyses))
	for index := range analyses {
		indexByVersion[analyses[index].AnalysisVersion] = index
	}

	rows, err := tx.Query(ctx, selectIncidentReviewsSQL, reportID)
	if err != nil {
		return err
	}
	defer rows.Close()

	for rows.Next() {
		var review humanReview
		if err := scanHumanReview(rows, &review); err != nil {
			return err
		}
		if analysisIndex, found := indexByVersion[review.AnalysisVersion]; found {
			analyses[analysisIndex].Reviews = append(analyses[analysisIndex].Reviews, review)
		}
	}
	return rows.Err()
}

func scanReviewQueueItem(row pgx.Row) (reviewQueueItem, int, error) {
	var item reviewQueueItem
	var reasonsJSON string
	var rawExcerpt string
	var latestID *string
	var latestDecision *string
	var latestCorrected *string
	var latestJustification *string
	var latestReviewer *string
	var latestCreatedAt *time.Time
	var total int

	err := row.Scan(
		&item.ReportID,
		&item.ACN,
		&item.NarrativeVersion,
		&item.ProfileID,
		&item.JobID,
		&item.AnalysisVersion,
		&item.AnalysisStatus,
		&item.ClassificationLabel,
		&reasonsJSON,
		&rawExcerpt,
		&item.CreatedAt,
		&item.ReviewCount,
		&latestID,
		&latestDecision,
		&latestCorrected,
		&latestJustification,
		&latestReviewer,
		&latestCreatedAt,
		&total,
	)
	if err != nil {
		return reviewQueueItem{}, 0, err
	}
	reasons, err := decodeReviewReasons(reasonsJSON)
	if err != nil {
		return reviewQueueItem{}, 0, err
	}
	item.ReviewReasons = reasons
	item.NarrativeExcerpt = buildNarrativeExcerpt(rawExcerpt, maxExcerptRunes)
	if latestID != nil && latestDecision != nil && latestJustification != nil && latestReviewer != nil && latestCreatedAt != nil {
		item.LatestReview = &humanReview{
			ReviewID:        *latestID,
			ReportID:        item.ReportID,
			AnalysisVersion: item.AnalysisVersion,
			Decision:        *latestDecision,
			CorrectedLabel:  latestCorrected,
			Justification:   *latestJustification,
			ReviewerID:      *latestReviewer,
			CreatedAt:       *latestCreatedAt,
		}
	}
	return item, total, nil
}

func decodeReviewReasons(raw string) ([]string, error) {
	var reasons []string
	if err := json.Unmarshal([]byte(raw), &reasons); err != nil {
		return nil, err
	}
	if reasons == nil {
		return make([]string, 0), nil
	}
	return reasons, nil
}
