package main

import (
	"context"
	"errors"

	"github.com/jackc/pgx/v5"
)

const (
	insertHumanReviewSQL = `
		WITH target AS (
			SELECT j.report_id, a.analysis_version
			FROM analyses a
			JOIN jobs j ON j.job_id = a.job_id
			WHERE j.report_id = $1
			  AND a.analysis_version = $2::uuid
			  AND j.analysis_version = a.analysis_version
			  AND j.state = 'succeeded'
		),
		inserted AS (
			INSERT INTO human_reviews (
				analysis_version, decision, corrected_label, justification, reviewer_id
			)
			SELECT t.analysis_version, $3, $4, $5, $6
			FROM target t
			RETURNING
				review_id::text, analysis_version::text, decision,
				corrected_label, justification, reviewer_id, created_at
		)
		SELECT
			i.review_id, t.report_id, i.analysis_version, i.decision,
			i.corrected_label, i.justification, i.reviewer_id, i.created_at
		FROM inserted i
		JOIN target t ON t.analysis_version::text = i.analysis_version`

	checkPublishedAnalysisExistsSQL = `
		SELECT 1
		FROM analyses a
		JOIN jobs j ON j.job_id = a.job_id
		WHERE j.report_id = $1
		  AND a.analysis_version = $2::uuid
		  AND j.analysis_version = a.analysis_version
		  AND j.state = 'succeeded'`

	selectHumanReviewsSQL = `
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
		  AND hr.analysis_version = $2::uuid
		  AND j.analysis_version = a.analysis_version
		  AND j.state = 'succeeded'
		ORDER BY hr.created_at DESC, hr.review_id DESC`
)

func (s *postgresStore) CreateReview(
	ctx context.Context,
	reportID string,
	analysisVersion string,
	request createHumanReviewRequest,
) (humanReview, error) {
	var created humanReview
	err := scanHumanReview(
		s.pool.QueryRow(
			ctx,
			insertHumanReviewSQL,
			reportID,
			analysisVersion,
			request.Decision,
			request.CorrectedLabel,
			request.Justification,
			request.ReviewerID,
		),
		&created,
	)
	if errors.Is(err, pgx.ErrNoRows) {
		return humanReview{}, ErrNotFound
	}
	return created, err
}

func (s *postgresStore) ListReviews(
	ctx context.Context,
	reportID string,
	analysisVersion string,
) ([]humanReview, error) {
	tx, err := s.pool.BeginTx(ctx, pgx.TxOptions{AccessMode: pgx.ReadOnly})
	if err != nil {
		return nil, err
	}
	defer tx.Rollback(ctx)

	var exists int
	err = tx.QueryRow(ctx, checkPublishedAnalysisExistsSQL, reportID, analysisVersion).Scan(&exists)
	if errors.Is(err, pgx.ErrNoRows) {
		return nil, ErrNotFound
	}
	if err != nil {
		return nil, err
	}

	rows, err := tx.Query(ctx, selectHumanReviewsSQL, reportID, analysisVersion)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	reviews := make([]humanReview, 0)
	for rows.Next() {
		var item humanReview
		if err := scanHumanReview(rows, &item); err != nil {
			return nil, err
		}
		reviews = append(reviews, item)
	}
	if err := rows.Err(); err != nil {
		return nil, err
	}
	if err := tx.Commit(ctx); err != nil {
		return nil, err
	}
	return reviews, nil
}

func scanHumanReview(row pgx.Row, target *humanReview) error {
	return row.Scan(
		&target.ReviewID,
		&target.ReportID,
		&target.AnalysisVersion,
		&target.Decision,
		&target.CorrectedLabel,
		&target.Justification,
		&target.ReviewerID,
		&target.CreatedAt,
	)
}
