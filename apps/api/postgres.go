package main

import (
	"context"
	"errors"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

const (
	insertReportSQL = `
		INSERT INTO reports (report_id, acn)
		VALUES ($1, $2)
		ON CONFLICT DO NOTHING`

	lockReportACNSQL = `
		SELECT acn
		FROM reports
		WHERE report_id = $1
		FOR UPDATE`

	selectNarrativeSQL = `
		SELECT report_id, narrative_version, source_revision, group_id, narrative_sha256, narrative
		FROM narratives
		WHERE report_id = $1 AND narrative_version = $2`

	insertNarrativeSQL = `
		INSERT INTO narratives (
			report_id, narrative_version, source_revision, group_id, narrative_sha256, narrative
		)
		VALUES ($1, $2, $3, $4, $5, $6)`

	selectProfileMaxAttemptsSQL = `
		SELECT p.max_attempts
		FROM narratives n
		JOIN analysis_profiles p ON p.profile_id = $3
		WHERE n.report_id = $1 AND n.narrative_version = $2`

	insertJobSQL = `
		INSERT INTO jobs (report_id, narrative_version, profile_id)
		VALUES ($1, $2, $3)
		ON CONFLICT (report_id, narrative_version, profile_id) DO NOTHING
		RETURNING
			job_id::text, report_id, narrative_version, profile_id, state,
			attempt_count, created_at, updated_at, available_at,
			lease_expires_at, last_error, analysis_version::text`

	selectJobByKeySQL = `
		SELECT
			job_id::text, report_id, narrative_version, profile_id, state,
			attempt_count, created_at, updated_at, available_at,
			lease_expires_at, last_error, analysis_version::text
		FROM jobs
		WHERE report_id = $1 AND narrative_version = $2 AND profile_id = $3`

	selectJobByIDSQL = `
		SELECT
			j.job_id::text, j.report_id, j.narrative_version, j.profile_id, j.state,
			j.attempt_count, j.created_at, j.updated_at, j.available_at,
			j.lease_expires_at, j.last_error, j.analysis_version::text, p.max_attempts
		FROM jobs j
		JOIN analysis_profiles p ON p.profile_id = j.profile_id
		WHERE j.job_id = $1::uuid`

	selectPublishedAnalysisSQL = `
		SELECT a.job_id::text, a.analysis_version::text, a.result::text
		FROM analyses a
		JOIN jobs j ON j.job_id = a.job_id
		WHERE j.report_id = $1
		  AND a.analysis_version = $2::uuid
		  AND j.analysis_version = a.analysis_version
		  AND j.state = 'succeeded'`
)

type postgresStore struct {
	pool *pgxpool.Pool
}

type storedNarrative struct {
	version        narrativeVersion
	sourceRevision string
	groupID        string
	narrative      string
}

func (stored storedNarrative) matches(request importRequest) bool {
	input := request.Input
	return stored.sourceRevision == request.SourceRevision &&
		stored.groupID == input.GroupID &&
		stored.version.NarrativeSHA256 == input.NarrativeSHA256 &&
		stored.narrative == input.Narrative
}

func newPostgresStore(ctx context.Context, databaseURL string) (*postgresStore, error) {
	pool, err := pgxpool.New(ctx, databaseURL)
	if err != nil {
		return nil, err
	}
	if err := pool.Ping(ctx); err != nil {
		pool.Close()
		return nil, err
	}
	return &postgresStore{pool: pool}, nil
}

func (s *postgresStore) Close() {
	s.pool.Close()
}

func (s *postgresStore) Ping(ctx context.Context) error {
	return s.pool.Ping(ctx)
}

func (s *postgresStore) Import(ctx context.Context, request importRequest) (narrativeVersion, bool, error) {
	tx, err := s.pool.Begin(ctx)
	if err != nil {
		return narrativeVersion{}, false, err
	}
	defer tx.Rollback(ctx)

	if err := ensureReportBinding(ctx, tx, request.Input.ReportID, request.ACN); err != nil {
		return narrativeVersion{}, false, err
	}
	existing, found, err := findNarrative(ctx, tx, request.Input.ReportID, request.Input.NarrativeVersion)
	if err != nil {
		return narrativeVersion{}, false, err
	}
	if found {
		if !existing.matches(request) {
			return narrativeVersion{}, false, ErrConflict
		}
		if err := tx.Commit(ctx); err != nil {
			return narrativeVersion{}, false, err
		}
		return existing.version, false, nil
	}
	if err := insertNarrative(ctx, tx, request); err != nil {
		return narrativeVersion{}, false, err
	}
	if err := tx.Commit(ctx); err != nil {
		return narrativeVersion{}, false, err
	}
	return narrativeVersionFromImport(request), true, nil
}

func (s *postgresStore) Schedule(ctx context.Context, reportID string, request scheduleRequest) (job, bool, error) {
	tx, err := s.pool.Begin(ctx)
	if err != nil {
		return job{}, false, err
	}
	defer tx.Rollback(ctx)

	maxAttempts, err := lookupProfileMaxAttempts(ctx, tx, reportID, request)
	if err != nil {
		return job{}, false, err
	}
	result, created, err := upsertJob(ctx, tx, reportID, request)
	if err != nil {
		return job{}, false, err
	}
	if err := tx.Commit(ctx); err != nil {
		return job{}, false, err
	}
	result.MaxAttempts = maxAttempts
	return result, created, nil
}

func (s *postgresStore) GetJob(ctx context.Context, jobID string) (job, error) {
	var result job
	err := scanJob(s.pool.QueryRow(ctx, selectJobByIDSQL, jobID), &result)
	if errors.Is(err, pgx.ErrNoRows) {
		return job{}, ErrNotFound
	}
	return result, err
}

func (s *postgresStore) GetAnalysis(ctx context.Context, reportID string, analysisVersion string) (publishedAnalysis, error) {
	var result publishedAnalysis
	err := s.pool.QueryRow(ctx, selectPublishedAnalysisSQL, reportID, analysisVersion).Scan(
		&result.JobID,
		&result.AnalysisVersion,
		&result.Result,
	)
	if errors.Is(err, pgx.ErrNoRows) {
		return publishedAnalysis{}, ErrNotFound
	}
	return result, err
}

func ensureReportBinding(ctx context.Context, tx pgx.Tx, reportID string, acn string) error {
	if _, err := tx.Exec(ctx, insertReportSQL, reportID, acn); err != nil {
		return err
	}
	var storedACN string
	err := tx.QueryRow(ctx, lockReportACNSQL, reportID).Scan(&storedACN)
	if errors.Is(err, pgx.ErrNoRows) {
		return ErrConflict
	}
	if err != nil {
		return err
	}
	if storedACN != acn {
		return ErrConflict
	}
	return nil
}

func findNarrative(ctx context.Context, tx pgx.Tx, reportID string, version string) (storedNarrative, bool, error) {
	var stored storedNarrative
	err := tx.QueryRow(ctx, selectNarrativeSQL, reportID, version).Scan(
		&stored.version.ReportID,
		&stored.version.NarrativeVersion,
		&stored.sourceRevision,
		&stored.groupID,
		&stored.version.NarrativeSHA256,
		&stored.narrative,
	)
	if errors.Is(err, pgx.ErrNoRows) {
		return storedNarrative{}, false, nil
	}
	if err != nil {
		return storedNarrative{}, false, err
	}
	return stored, true, nil
}

func insertNarrative(ctx context.Context, tx pgx.Tx, request importRequest) error {
	input := request.Input
	_, err := tx.Exec(
		ctx,
		insertNarrativeSQL,
		input.ReportID,
		input.NarrativeVersion,
		request.SourceRevision,
		input.GroupID,
		input.NarrativeSHA256,
		input.Narrative,
	)
	return err
}

func narrativeVersionFromImport(request importRequest) narrativeVersion {
	return narrativeVersion{
		ReportID:         request.Input.ReportID,
		NarrativeVersion: request.Input.NarrativeVersion,
		NarrativeSHA256:  request.Input.NarrativeSHA256,
	}
}

func lookupProfileMaxAttempts(ctx context.Context, tx pgx.Tx, reportID string, request scheduleRequest) (int, error) {
	var maxAttempts int
	err := tx.QueryRow(ctx, selectProfileMaxAttemptsSQL, reportID, request.NarrativeVersion, request.ProfileID).Scan(&maxAttempts)
	if errors.Is(err, pgx.ErrNoRows) {
		return 0, ErrNotFound
	}
	return maxAttempts, err
}

func upsertJob(ctx context.Context, tx pgx.Tx, reportID string, request scheduleRequest) (job, bool, error) {
	var result job
	err := scanJobRecord(tx.QueryRow(ctx, insertJobSQL, reportID, request.NarrativeVersion, request.ProfileID), &result)
	if err == nil {
		return result, true, nil
	}
	if !errors.Is(err, pgx.ErrNoRows) {
		return job{}, false, err
	}
	err = scanJobRecord(tx.QueryRow(ctx, selectJobByKeySQL, reportID, request.NarrativeVersion, request.ProfileID), &result)
	return result, false, err
}

func jobScanFields(result *job) []any {
	return []any{
		&result.JobID,
		&result.ReportID,
		&result.NarrativeVersion,
		&result.ProfileID,
		&result.State,
		&result.AttemptCount,
		&result.CreatedAt,
		&result.UpdatedAt,
		&result.AvailableAt,
		&result.LeaseExpiresAt,
		&result.LastError,
		&result.AnalysisVersion,
	}
}

func scanJob(row pgx.Row, result *job) error {
	return row.Scan(append(jobScanFields(result), &result.MaxAttempts)...)
}

func scanJobRecord(row pgx.Row, result *job) error {
	return row.Scan(jobScanFields(result)...)
}
