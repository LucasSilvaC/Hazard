package main

import (
	"context"

	"github.com/jackc/pgx/v5"
)

const (
	selectOverviewTotalsSQL = `
		WITH published_analyses AS (
			SELECT
				a.analysis_version,
				a.result ->> 'status' AS status,
				EXISTS (
					SELECT 1
					FROM human_reviews hr
					WHERE hr.analysis_version = a.analysis_version
				) AS has_review
			FROM analyses a
			JOIN jobs j ON j.job_id = a.job_id
			WHERE j.analysis_version = a.analysis_version
			  AND j.state = 'succeeded'
		),
		published_reviews AS (
			SELECT hr.decision
			FROM human_reviews hr
			JOIN published_analyses pa ON pa.analysis_version = hr.analysis_version
		)
		SELECT
			(SELECT COUNT(*)::int FROM reports) AS total_reports,
			(SELECT COUNT(*)::int FROM narratives) AS total_narratives,
			(SELECT COUNT(*)::int FROM published_analyses) AS total_analyses,
			(SELECT COUNT(*) FILTER (WHERE status = 'completed')::int FROM published_analyses) AS completed_analyses,
			(SELECT COUNT(*) FILTER (WHERE status = 'review_required')::int FROM published_analyses) AS review_required_analyses,
			(SELECT COUNT(*) FILTER (WHERE NOT has_review)::int FROM published_analyses) AS pending_review_count,
			(SELECT COUNT(*) FILTER (WHERE has_review)::int FROM published_analyses) AS reviewed_analyses_count,
			(SELECT COUNT(*) FILTER (WHERE state IN ('queued', 'running'))::int FROM jobs) AS active_jobs_count,
			(SELECT COUNT(*) FILTER (WHERE state = 'failed')::int FROM jobs) AS failed_jobs_count,
			(SELECT COUNT(*) FILTER (WHERE decision = 'approved')::int FROM published_reviews) AS approved_reviews,
			(SELECT COUNT(*) FILTER (WHERE decision = 'corrected')::int FROM published_reviews) AS corrected_reviews,
			(SELECT COUNT(*) FILTER (WHERE decision = 'rejected')::int FROM published_reviews) AS rejected_reviews`

	selectOverviewTaxonomySQL = `
		WITH taxonomy(label, sort_order) AS (
			VALUES
				('Human Factors', 1),
				('Aircraft', 2),
				('Procedure', 3),
				('Company Policy', 4),
				('Documentation', 5),
				('Parts and Tools', 6),
				('Other Operations', 7)
		),
		published_analyses AS (
			SELECT
				a.analysis_version,
				a.result #>> '{published,classification,label}' AS engine_label
			FROM analyses a
			JOIN jobs j ON j.job_id = a.job_id
			WHERE j.analysis_version = a.analysis_version
			  AND j.state = 'succeeded'
		),
		engine_counts AS (
			SELECT
				engine_label AS label,
				COUNT(*)::int AS engine_count
			FROM published_analyses
			WHERE engine_label IS NOT NULL
			GROUP BY engine_label
		),
		human_counts AS (
			SELECT
				hr.corrected_label AS label,
				COUNT(*)::int AS human_corrected_count
			FROM human_reviews hr
			JOIN published_analyses pa ON pa.analysis_version = hr.analysis_version
			WHERE hr.decision = 'corrected'
			  AND hr.corrected_label IS NOT NULL
			GROUP BY hr.corrected_label
		)
		SELECT
			t.label,
			COALESCE(e.engine_count, 0)::int AS engine_count,
			COALESCE(h.human_corrected_count, 0)::int AS human_corrected_count
		FROM taxonomy t
		LEFT JOIN engine_counts e ON e.label = t.label
		LEFT JOIN human_counts h ON h.label = t.label
		ORDER BY t.sort_order ASC`

	selectOverviewDailySeriesSQL = `
		WITH bounds AS (
			SELECT
				((CURRENT_TIMESTAMP AT TIME ZONE 'UTC')::date - ($1::int - 1)) AS start_day,
				(CURRENT_TIMESTAMP AT TIME ZONE 'UTC')::date AS end_day
		),
		ts_bounds AS (
			SELECT
				start_day,
				end_day,
				(start_day::timestamp AT TIME ZONE 'UTC') AS start_ts,
				((end_day + 1)::timestamp AT TIME ZONE 'UTC') AS end_ts
			FROM bounds
		),
		days AS (
			SELECT gs::date AS day
			FROM ts_bounds b,
			     generate_series(b.start_day::timestamp, b.end_day::timestamp, interval '1 day') AS gs
		),
		daily_jobs AS (
			SELECT
				(j.created_at AT TIME ZONE 'UTC')::date AS day,
				COUNT(*)::int AS jobs_created
			FROM jobs j
			CROSS JOIN ts_bounds b
			WHERE j.created_at >= b.start_ts
			  AND j.created_at < b.end_ts
			GROUP BY 1
		),
		daily_analyses AS (
			SELECT
				(a.created_at AT TIME ZONE 'UTC')::date AS day,
				COUNT(*) FILTER (WHERE a.result ->> 'status' = 'completed')::int AS completed_analyses,
				COUNT(*) FILTER (WHERE a.result ->> 'status' = 'review_required')::int AS review_required_analyses
			FROM analyses a
			JOIN jobs j ON j.job_id = a.job_id
			CROSS JOIN ts_bounds b
			WHERE j.analysis_version = a.analysis_version
			  AND j.state = 'succeeded'
			  AND a.created_at >= b.start_ts
			  AND a.created_at < b.end_ts
			GROUP BY 1
		),
		daily_reviews AS (
			SELECT
				(hr.created_at AT TIME ZONE 'UTC')::date AS day,
				COUNT(*)::int AS human_reviews
			FROM human_reviews hr
			JOIN analyses a ON a.analysis_version = hr.analysis_version
			JOIN jobs j ON j.job_id = a.job_id
			CROSS JOIN ts_bounds b
			WHERE j.analysis_version = a.analysis_version
			  AND j.state = 'succeeded'
			  AND hr.created_at >= b.start_ts
			  AND hr.created_at < b.end_ts
			GROUP BY 1
		)
		SELECT
			to_char(d.day, 'YYYY-MM-DD') AS date,
			COALESCE(dj.jobs_created, 0)::int AS jobs_created,
			COALESCE(da.completed_analyses, 0)::int AS completed_analyses,
			COALESCE(da.review_required_analyses, 0)::int AS review_required_analyses,
			COALESCE(dr.human_reviews, 0)::int AS human_reviews
		FROM days d
		LEFT JOIN daily_jobs dj ON dj.day = d.day
		LEFT JOIN daily_analyses da ON da.day = d.day
		LEFT JOIN daily_reviews dr ON dr.day = d.day
		ORDER BY d.day ASC`

	selectAvailableProfileIDsSQL = `
		SELECT profile_id
		FROM analysis_profiles
		ORDER BY profile_id ASC`

	selectProfileBudgetsSQL = `
		SELECT
			profile_id,
			btrim(currency) AS currency,
			budget_limit::double precision,
			per_call_cap::double precision,
			spent::double precision,
			held::double precision,
			GREATEST(budget_limit - spent - held, 0)::double precision AS remaining,
			overrun,
			rate_card_version,
			profile_fingerprint,
			updated_at
		FROM inference_budgets
		WHERE ($1 = '' OR profile_id = $1)
		ORDER BY profile_id ASC`

	selectInferenceSummarySQL = `
		WITH filtered_calls AS (
			SELECT status
			FROM inference_calls
			WHERE ($1 = '' OR profile_id = $1)
		),
		filtered_budgets AS (
			SELECT spent, held
			FROM inference_budgets
			WHERE ($1 = '' OR profile_id = $1)
		)
		SELECT
			(SELECT COUNT(*) FILTER (WHERE status = 'settled')::int FROM filtered_calls) AS settled_calls,
			(SELECT COUNT(*) FILTER (WHERE status = 'in_flight')::int FROM filtered_calls) AS in_flight_calls,
			(SELECT COUNT(*) FILTER (WHERE status = 'unknown')::int FROM filtered_calls) AS unknown_calls,
			(SELECT COUNT(*)::int FROM filtered_calls) AS total_calls,
			(SELECT COALESCE(SUM(spent), 0)::double precision FROM filtered_budgets) AS total_spent,
			(SELECT COALESCE(SUM(held), 0)::double precision FROM filtered_budgets) AS total_held,
			(SELECT COUNT(*)::int FROM inference_cache WHERE ($1 = '' OR profile_id = $1)) AS cache_entries,
			(
				SELECT COUNT(*)::int
				FROM analyses a
				JOIN jobs j ON j.job_id = a.job_id
				WHERE j.analysis_version = a.analysis_version
				  AND j.state = 'succeeded'
				  AND a.result ->> 'status' = 'completed'
				  AND ($1 = '' OR j.profile_id = $1)
			) AS completed_analyses`

	selectJobReliabilitySQL = `
		WITH filtered_jobs AS (
			SELECT job_id, state, attempt_count
			FROM jobs
			WHERE ($1 = '' OR profile_id = $1)
		),
		filtered_attempts AS (
			SELECT ja.outcome
			FROM job_attempts ja
			JOIN filtered_jobs fj ON fj.job_id = ja.job_id
		)
		SELECT
			(SELECT COUNT(*)::int FROM filtered_jobs) AS total_jobs,
			(SELECT COUNT(*)::int FROM filtered_attempts) AS total_attempts,
			(SELECT COUNT(*) FILTER (WHERE attempt_count > 1)::int FROM filtered_jobs) AS retried_jobs,
			(SELECT COUNT(*) FILTER (WHERE state = 'queued')::int FROM filtered_jobs) AS queued_jobs,
			(SELECT COUNT(*) FILTER (WHERE state = 'running')::int FROM filtered_jobs) AS running_jobs,
			(SELECT COUNT(*) FILTER (WHERE state = 'succeeded')::int FROM filtered_jobs) AS succeeded_jobs,
			(SELECT COUNT(*) FILTER (WHERE state = 'failed')::int FROM filtered_jobs) AS failed_jobs,
			(SELECT COUNT(*) FILTER (WHERE outcome = 'completed')::int FROM filtered_attempts) AS completed_outcomes,
			(SELECT COUNT(*) FILTER (WHERE outcome = 'review_required')::int FROM filtered_attempts) AS review_required_outcomes,
			(SELECT COUNT(*) FILTER (WHERE outcome = 'retryable_error')::int FROM filtered_attempts) AS retryable_error_outcomes,
			(SELECT COUNT(*) FILTER (WHERE outcome = 'terminal_error')::int FROM filtered_attempts) AS terminal_error_outcomes,
			(SELECT COUNT(*) FILTER (WHERE outcome = 'lease_expired')::int FROM filtered_attempts) AS lease_expired_outcomes`

	selectTopJobErrorsSQL = `
		SELECT
			btrim(last_error) AS error_code,
			COUNT(*)::int AS count
		FROM jobs
		WHERE ($1 = '' OR profile_id = $1)
		  AND last_error IS NOT NULL
		  AND length(btrim(last_error)) > 0
		GROUP BY btrim(last_error)
		ORDER BY count DESC, error_code ASC
		LIMIT 10`

	selectEngineVersionsSQL = `
		SELECT
			j.profile_id,
			COALESCE(NULLIF(btrim(a.result ->> 'graph_version'), ''), 'unknown') AS graph_version,
			COALESCE(NULLIF(btrim(a.result ->> 'prompt_version'), ''), 'unknown') AS prompt_version,
			COUNT(*) FILTER (WHERE a.result ->> 'status' = 'completed')::int AS completed_count,
			COUNT(*) FILTER (WHERE a.result ->> 'status' = 'review_required')::int AS review_required_count,
			COUNT(*)::int AS total_count
		FROM analyses a
		JOIN jobs j ON j.job_id = a.job_id
		WHERE j.analysis_version = a.analysis_version
		  AND j.state = 'succeeded'
		  AND ($1 = '' OR j.profile_id = $1)
		GROUP BY 1, 2, 3
		ORDER BY total_count DESC, profile_id ASC, graph_version ASC, prompt_version ASC`
)

func (s *postgresStore) GetOverview(ctx context.Context, windowDays int) (overviewResponse, error) {
	tx, err := s.pool.BeginTx(ctx, pgx.TxOptions{IsoLevel: pgx.RepeatableRead, AccessMode: pgx.ReadOnly})
	if err != nil {
		return overviewResponse{}, err
	}
	defer tx.Rollback(ctx)

	result := overviewResponse{WindowDays: windowDays}
	if err := queryOverviewTotals(ctx, tx, &result.Totals, &result.ReviewDecisions); err != nil {
		return overviewResponse{}, err
	}
	result.TaxonomyDistribution, err = queryOverviewTaxonomy(ctx, tx)
	if err != nil {
		return overviewResponse{}, err
	}
	result.DailySeries, err = queryOverviewDailySeries(ctx, tx, windowDays)
	if err != nil {
		return overviewResponse{}, err
	}
	if err := tx.Commit(ctx); err != nil {
		return overviewResponse{}, err
	}
	return normalizeOverviewResponse(result, windowDays), nil
}

func (s *postgresStore) GetAiOperations(ctx context.Context, profileID string) (aiOperationsResponse, error) {
	tx, err := s.pool.BeginTx(ctx, pgx.TxOptions{IsoLevel: pgx.RepeatableRead, AccessMode: pgx.ReadOnly})
	if err != nil {
		return aiOperationsResponse{}, err
	}
	defer tx.Rollback(ctx)

	var result aiOperationsResponse
	result.AvailableProfiles, err = queryAvailableProfileIDs(ctx, tx)
	if err != nil {
		return aiOperationsResponse{}, err
	}
	result.Budgets, err = queryProfileBudgets(ctx, tx, profileID)
	if err != nil {
		return aiOperationsResponse{}, err
	}
	result.InferenceSummary, err = queryInferenceSummary(ctx, tx, profileID, result.Budgets)
	if err != nil {
		return aiOperationsResponse{}, err
	}
	result.JobReliability, err = queryJobReliability(ctx, tx, profileID)
	if err != nil {
		return aiOperationsResponse{}, err
	}
	result.EngineVersions, err = queryEngineVersions(ctx, tx, profileID)
	if err != nil {
		return aiOperationsResponse{}, err
	}
	if err := tx.Commit(ctx); err != nil {
		return aiOperationsResponse{}, err
	}
	return normalizeAiOperationsResponse(result, profileID), nil
}

func queryOverviewTotals(
	ctx context.Context,
	tx pgx.Tx,
	totals *overviewTotals,
	decisions *reviewDecisionTotals,
) error {
	return tx.QueryRow(ctx, selectOverviewTotalsSQL).Scan(
		&totals.TotalReports,
		&totals.TotalNarratives,
		&totals.TotalAnalyses,
		&totals.CompletedAnalyses,
		&totals.ReviewRequiredAnalyses,
		&totals.PendingReviewCount,
		&totals.ReviewedAnalysesCount,
		&totals.ActiveJobsCount,
		&totals.FailedJobsCount,
		&decisions.Approved,
		&decisions.Corrected,
		&decisions.Rejected,
	)
}

func queryOverviewTaxonomy(ctx context.Context, tx pgx.Tx) ([]taxonomyDistributionItem, error) {
	rows, err := tx.Query(ctx, selectOverviewTaxonomySQL)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	items := make([]taxonomyDistributionItem, 0, len(validTaxonomy))
	for rows.Next() {
		var item taxonomyDistributionItem
		if err := rows.Scan(&item.Label, &item.EngineCount, &item.HumanCorrectedCount); err != nil {
			return nil, err
		}
		items = append(items, item)
	}
	return items, rows.Err()
}

func queryOverviewDailySeries(ctx context.Context, tx pgx.Tx, windowDays int) ([]dailyActivityPoint, error) {
	rows, err := tx.Query(ctx, selectOverviewDailySeriesSQL, windowDays)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	series := make([]dailyActivityPoint, 0, windowDays)
	for rows.Next() {
		var point dailyActivityPoint
		err := rows.Scan(
			&point.Date,
			&point.JobsCreated,
			&point.CompletedAnalyses,
			&point.ReviewRequiredAnalyses,
			&point.HumanReviews,
		)
		if err != nil {
			return nil, err
		}
		series = append(series, point)
	}
	return series, rows.Err()
}

func queryAvailableProfileIDs(ctx context.Context, tx pgx.Tx) ([]string, error) {
	rows, err := tx.Query(ctx, selectAvailableProfileIDsSQL)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	profiles := make([]string, 0)
	for rows.Next() {
		var profileID string
		if err := rows.Scan(&profileID); err != nil {
			return nil, err
		}
		profiles = append(profiles, profileID)
	}
	return profiles, rows.Err()
}

func queryProfileBudgets(ctx context.Context, tx pgx.Tx, profileID string) ([]profileBudgetSummary, error) {
	rows, err := tx.Query(ctx, selectProfileBudgetsSQL, profileID)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	budgets := make([]profileBudgetSummary, 0)
	for rows.Next() {
		var item profileBudgetSummary
		err := rows.Scan(
			&item.ProfileID,
			&item.Currency,
			&item.BudgetLimit,
			&item.PerCallCap,
			&item.Spent,
			&item.Held,
			&item.Remaining,
			&item.Overrun,
			&item.RateCardVersion,
			&item.ProfileFingerprint,
			&item.UpdatedAt,
		)
		if err != nil {
			return nil, err
		}
		budgets = append(budgets, item)
	}
	return budgets, rows.Err()
}

func queryInferenceSummary(
	ctx context.Context,
	tx pgx.Tx,
	profileID string,
	budgets []profileBudgetSummary,
) (inferenceOperationsSummary, error) {
	var summary inferenceOperationsSummary
	err := tx.QueryRow(ctx, selectInferenceSummarySQL, profileID).Scan(
		&summary.SettledCalls,
		&summary.InFlightCalls,
		&summary.UnknownCalls,
		&summary.TotalCalls,
		&summary.TotalSpent,
		&summary.TotalHeld,
		&summary.CacheEntries,
		&summary.CompletedAnalyses,
	)
	if err != nil {
		return inferenceOperationsSummary{}, err
	}
	summary.Currency = resolveSingleCurrency(budgets)
	summary.CostPerCompletedAnalysis = computeCostPerCompletedAnalysis(summary.TotalSpent, summary.CompletedAnalyses)
	return summary, nil
}

func queryJobReliability(ctx context.Context, tx pgx.Tx, profileID string) (jobReliabilitySummary, error) {
	var summary jobReliabilitySummary
	err := tx.QueryRow(ctx, selectJobReliabilitySQL, profileID).Scan(
		&summary.TotalJobs,
		&summary.TotalAttempts,
		&summary.RetriedJobs,
		&summary.States.Queued,
		&summary.States.Running,
		&summary.States.Succeeded,
		&summary.States.Failed,
		&summary.Outcomes.Completed,
		&summary.Outcomes.ReviewRequired,
		&summary.Outcomes.RetryableError,
		&summary.Outcomes.TerminalError,
		&summary.Outcomes.LeaseExpired,
	)
	if err != nil {
		return jobReliabilitySummary{}, err
	}
	summary.RetryRate = computeRetryRate(summary.RetriedJobs, summary.TotalJobs)
	summary.TopErrors, err = queryTopJobErrors(ctx, tx, profileID)
	if err != nil {
		return jobReliabilitySummary{}, err
	}
	return summary, nil
}

func queryTopJobErrors(ctx context.Context, tx pgx.Tx, profileID string) ([]jobErrorCount, error) {
	rows, err := tx.Query(ctx, selectTopJobErrorsSQL, profileID)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	errorsList := make([]jobErrorCount, 0)
	for rows.Next() {
		var item jobErrorCount
		if err := rows.Scan(&item.ErrorCode, &item.Count); err != nil {
			return nil, err
		}
		errorsList = append(errorsList, item)
	}
	return errorsList, rows.Err()
}

func queryEngineVersions(ctx context.Context, tx pgx.Tx, profileID string) ([]engineVersionUsage, error) {
	rows, err := tx.Query(ctx, selectEngineVersionsSQL, profileID)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	versions := make([]engineVersionUsage, 0)
	for rows.Next() {
		var item engineVersionUsage
		err := rows.Scan(
			&item.ProfileID,
			&item.GraphVersion,
			&item.PromptVersion,
			&item.CompletedCount,
			&item.ReviewRequiredCount,
			&item.TotalCount,
		)
		if err != nil {
			return nil, err
		}
		versions = append(versions, item)
	}
	return versions, rows.Err()
}
