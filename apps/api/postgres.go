package main

import (
	"context"
	"errors"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

type postgresStore struct {
	pool *pgxpool.Pool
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
	input := request.Input
	tx, err := s.pool.Begin(ctx)
	if err != nil {
		return narrativeVersion{}, false, err
	}
	defer tx.Rollback(ctx)
	if _, err := tx.Exec(ctx, `INSERT INTO reports (report_id, acn) VALUES ($1, $2) ON CONFLICT DO NOTHING`, input.ReportID, request.ACN); err != nil {
		return narrativeVersion{}, false, err
	}
	var acn string
	err = tx.QueryRow(ctx, `SELECT acn FROM reports WHERE report_id = $1 FOR UPDATE`, input.ReportID).Scan(&acn)
	if errors.Is(err, pgx.ErrNoRows) {
		return narrativeVersion{}, false, ErrConflict
	}
	if err != nil {
		return narrativeVersion{}, false, err
	}
	if acn != request.ACN {
		return narrativeVersion{}, false, ErrConflict
	}
	var stored narrativeVersion
	var sourceRevision string
	var groupID string
	var narrative string
	err = tx.QueryRow(ctx, `SELECT report_id, narrative_version, source_revision, group_id, narrative_sha256, narrative FROM narratives WHERE report_id = $1 AND narrative_version = $2`, input.ReportID, input.NarrativeVersion).Scan(&stored.ReportID, &stored.NarrativeVersion, &sourceRevision, &groupID, &stored.NarrativeSHA256, &narrative)
	if err == nil {
		if sourceRevision != request.SourceRevision || groupID != input.GroupID || stored.NarrativeSHA256 != input.NarrativeSHA256 || narrative != input.Narrative {
			return narrativeVersion{}, false, ErrConflict
		}
		if err := tx.Commit(ctx); err != nil {
			return narrativeVersion{}, false, err
		}
		return stored, false, nil
	}
	if !errors.Is(err, pgx.ErrNoRows) {
		return narrativeVersion{}, false, err
	}
	if _, err := tx.Exec(ctx, `INSERT INTO narratives (report_id, narrative_version, source_revision, group_id, narrative_sha256, narrative) VALUES ($1, $2, $3, $4, $5, $6)`, input.ReportID, input.NarrativeVersion, request.SourceRevision, input.GroupID, input.NarrativeSHA256, input.Narrative); err != nil {
		return narrativeVersion{}, false, err
	}
	if err := tx.Commit(ctx); err != nil {
		return narrativeVersion{}, false, err
	}
	return narrativeVersion{ReportID: input.ReportID, NarrativeVersion: input.NarrativeVersion, NarrativeSHA256: input.NarrativeSHA256}, true, nil
}

func (s *postgresStore) Schedule(ctx context.Context, reportID string, request scheduleRequest) (job, bool, error) {
	tx, err := s.pool.Begin(ctx)
	if err != nil {
		return job{}, false, err
	}
	defer tx.Rollback(ctx)
	var maxAttempts int
	err = tx.QueryRow(ctx, `SELECT p.max_attempts FROM narratives n JOIN analysis_profiles p ON p.profile_id = $3 WHERE n.report_id = $1 AND n.narrative_version = $2`, reportID, request.NarrativeVersion, request.ProfileID).Scan(&maxAttempts)
	if errors.Is(err, pgx.ErrNoRows) {
		return job{}, false, ErrNotFound
	}
	if err != nil {
		return job{}, false, err
	}
	var result job
	err = scanJobRecord(tx.QueryRow(ctx, `INSERT INTO jobs (report_id, narrative_version, profile_id) VALUES ($1, $2, $3) ON CONFLICT (report_id, narrative_version, profile_id) DO NOTHING RETURNING job_id::text, report_id, narrative_version, profile_id, state, attempt_count, created_at, updated_at, available_at, lease_expires_at, last_error, analysis_version::text`, reportID, request.NarrativeVersion, request.ProfileID), &result)
	created := err == nil
	if errors.Is(err, pgx.ErrNoRows) {
		err = scanJobRecord(tx.QueryRow(ctx, `SELECT job_id::text, report_id, narrative_version, profile_id, state, attempt_count, created_at, updated_at, available_at, lease_expires_at, last_error, analysis_version::text FROM jobs WHERE report_id = $1 AND narrative_version = $2 AND profile_id = $3`, reportID, request.NarrativeVersion, request.ProfileID), &result)
	}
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
	err := scanJob(s.pool.QueryRow(ctx, `SELECT j.job_id::text, j.report_id, j.narrative_version, j.profile_id, j.state, j.attempt_count, j.created_at, j.updated_at, j.available_at, j.lease_expires_at, j.last_error, j.analysis_version::text, p.max_attempts FROM jobs j JOIN analysis_profiles p ON p.profile_id = j.profile_id WHERE j.job_id = $1::uuid`, jobID), &result)
	if errors.Is(err, pgx.ErrNoRows) {
		return job{}, ErrNotFound
	}
	return result, err
}

func (s *postgresStore) GetAnalysis(ctx context.Context, reportID string, analysisVersion string) (publishedAnalysis, error) {
	var result publishedAnalysis
	err := s.pool.QueryRow(ctx, `SELECT a.job_id::text, a.analysis_version::text, a.result::text FROM analyses a JOIN jobs j ON j.job_id = a.job_id WHERE j.report_id = $1 AND a.analysis_version = $2::uuid AND j.analysis_version = a.analysis_version AND j.state = 'succeeded'`, reportID, analysisVersion).Scan(&result.JobID, &result.AnalysisVersion, &result.Result)
	if errors.Is(err, pgx.ErrNoRows) {
		return publishedAnalysis{}, ErrNotFound
	}
	return result, err
}

func scanJob(row pgx.Row, result *job) error {
	return row.Scan(&result.JobID, &result.ReportID, &result.NarrativeVersion, &result.ProfileID, &result.State, &result.AttemptCount, &result.CreatedAt, &result.UpdatedAt, &result.AvailableAt, &result.LeaseExpiresAt, &result.LastError, &result.AnalysisVersion, &result.MaxAttempts)
}

func scanJobRecord(row pgx.Row, result *job) error {
	return row.Scan(&result.JobID, &result.ReportID, &result.NarrativeVersion, &result.ProfileID, &result.State, &result.AttemptCount, &result.CreatedAt, &result.UpdatedAt, &result.AvailableAt, &result.LeaseExpiresAt, &result.LastError, &result.AnalysisVersion)
}
