package main

import (
	"context"
	"encoding/json"
	"errors"
	"time"
)

var (
	ErrConflict = errors.New("conflict")
	ErrNotFound = errors.New("not found")
)

type store interface {
	Ping(context.Context) error
	Import(context.Context, importRequest) (narrativeVersion, bool, error)
	Schedule(context.Context, string, scheduleRequest) (job, bool, error)
	GetJob(context.Context, string) (job, error)
	GetAnalysis(context.Context, string, string) (publishedAnalysis, error)
	ListAnalysisProfiles(context.Context) ([]analysisProfile, error)
	ListIncidents(context.Context, incidentFilter) (incidentList, error)
	GetIncident(context.Context, string) (incidentDetail, error)
	ListReviewQueue(context.Context, reviewQueueFilter) (reviewQueueList, error)
	CreateReview(context.Context, string, string, createHumanReviewRequest) (humanReview, error)
	ListReviews(context.Context, string, string) ([]humanReview, error)
	GetOverview(context.Context, int) (overviewResponse, error)
	GetAiOperations(context.Context, string) (aiOperationsResponse, error)
}

type analysisInput struct {
	SchemaVersion    json.RawMessage `json:"schema_version,omitempty"`
	ReportID         string          `json:"report_id"`
	GroupID          string          `json:"group_id"`
	NarrativeVersion string          `json:"narrative_version"`
	NarrativeSHA256  string          `json:"narrative_sha256"`
	Narrative        string          `json:"narrative"`
}

type importRequest struct {
	ACN            string        `json:"acn"`
	SourceRevision string        `json:"source_revision"`
	Input          analysisInput `json:"input"`
}

type scheduleRequest struct {
	NarrativeVersion string `json:"narrative_version"`
	ProfileID        string `json:"profile_id"`
}

type narrativeVersion struct {
	ReportID         string `json:"report_id"`
	NarrativeVersion string `json:"narrative_version"`
	NarrativeSHA256  string `json:"narrative_sha256"`
}

type job struct {
	JobID            string     `json:"job_id"`
	ReportID         string     `json:"report_id"`
	NarrativeVersion string     `json:"narrative_version"`
	ProfileID        string     `json:"profile_id"`
	State            string     `json:"state"`
	AttemptCount     int        `json:"attempt_count"`
	MaxAttempts      int        `json:"max_attempts"`
	CreatedAt        time.Time  `json:"created_at"`
	UpdatedAt        time.Time  `json:"updated_at"`
	AvailableAt      time.Time  `json:"available_at"`
	LeaseExpiresAt   *time.Time `json:"lease_expires_at"`
	LastError        *string    `json:"last_error"`
	AnalysisVersion  *string    `json:"analysis_version"`
}

type publishedAnalysis struct {
	JobID           string          `json:"job_id"`
	AnalysisVersion string          `json:"analysis_version"`
	Result          json.RawMessage `json:"result"`
}

type analysisProfile struct {
	ProfileID         string `json:"profile_id"`
	MaxAttempts       int    `json:"max_attempts"`
	LeaseSeconds      int    `json:"lease_seconds"`
	RetryDelaySeconds int    `json:"retry_delay_seconds"`
}

type analysisProfileList struct {
	Items []analysisProfile `json:"items"`
}

type humanReview struct {
	ReviewID        string    `json:"review_id"`
	ReportID        string    `json:"report_id"`
	AnalysisVersion string    `json:"analysis_version"`
	Decision        string    `json:"decision"`
	CorrectedLabel  *string   `json:"corrected_label"`
	Justification   string    `json:"justification"`
	ReviewerID      string    `json:"reviewer_id"`
	CreatedAt       time.Time `json:"created_at"`
}

type humanReviewList struct {
	Items []humanReview `json:"items"`
}

type createHumanReviewRequest struct {
	Decision       string  `json:"decision"`
	CorrectedLabel *string `json:"corrected_label"`
	Justification  string  `json:"justification"`
	ReviewerID     string  `json:"reviewer_id"`
}

type incidentFilter struct {
	Query          string
	JobState       string
	AnalysisStatus string
	ReviewState    string
	Limit          int
}

type incidentSummary struct {
	ReportID                  string     `json:"report_id"`
	ACN                       string     `json:"acn"`
	NarrativeCount            int        `json:"narrative_count"`
	LatestNarrativeVersion    string     `json:"latest_narrative_version"`
	LatestJobID               *string    `json:"latest_job_id"`
	LatestJobState            *string    `json:"latest_job_state"`
	LatestProfileID           *string    `json:"latest_profile_id"`
	LatestAnalysisVersion     *string    `json:"latest_analysis_version"`
	LatestAnalysisStatus      *string    `json:"latest_analysis_status"`
	LatestClassificationLabel *string    `json:"latest_classification_label"`
	ReviewCount               int        `json:"review_count"`
	LatestReviewDecision      *string    `json:"latest_review_decision"`
	UpdatedAt                 *time.Time `json:"updated_at"`
}

type incidentList struct {
	Items []incidentSummary `json:"items"`
	Total int               `json:"total"`
}

type narrativeDetail struct {
	ReportID         string `json:"report_id"`
	NarrativeVersion string `json:"narrative_version"`
	SourceRevision   string `json:"source_revision"`
	GroupID          string `json:"group_id"`
	NarrativeSHA256  string `json:"narrative_sha256"`
	Narrative        string `json:"narrative"`
}

type publishedAnalysisDetail struct {
	JobID            string          `json:"job_id"`
	AnalysisVersion  string          `json:"analysis_version"`
	NarrativeVersion string          `json:"narrative_version"`
	ProfileID        string          `json:"profile_id"`
	CreatedAt        time.Time       `json:"created_at"`
	Result           json.RawMessage `json:"result"`
	Reviews          []humanReview   `json:"reviews"`
}

type incidentDetail struct {
	ReportID   string                    `json:"report_id"`
	ACN        string                    `json:"acn"`
	Narratives []narrativeDetail         `json:"narratives"`
	Jobs       []job                     `json:"jobs"`
	Analyses   []publishedAnalysisDetail `json:"analyses"`
}

type reviewQueueFilter struct {
	Status string
	Limit  int
	Offset int
}

type reviewQueueItem struct {
	ReportID            string       `json:"report_id"`
	ACN                 string       `json:"acn"`
	NarrativeVersion    string       `json:"narrative_version"`
	ProfileID           string       `json:"profile_id"`
	JobID               string       `json:"job_id"`
	AnalysisVersion     string       `json:"analysis_version"`
	AnalysisStatus      string       `json:"analysis_status"`
	ClassificationLabel *string      `json:"classification_label"`
	ReviewReasons       []string     `json:"review_reasons"`
	NarrativeExcerpt    string       `json:"narrative_excerpt"`
	CreatedAt           time.Time    `json:"created_at"`
	ReviewCount         int          `json:"review_count"`
	LatestReview        *humanReview `json:"latest_review"`
}

type reviewQueueList struct {
	Items []reviewQueueItem `json:"items"`
	Total int               `json:"total"`
}

type overviewTotals struct {
	TotalReports           int `json:"total_reports"`
	TotalNarratives        int `json:"total_narratives"`
	TotalAnalyses          int `json:"total_analyses"`
	CompletedAnalyses      int `json:"completed_analyses"`
	ReviewRequiredAnalyses int `json:"review_required_analyses"`
	PendingReviewCount     int `json:"pending_review_count"`
	ReviewedAnalysesCount  int `json:"reviewed_analyses_count"`
	ActiveJobsCount        int `json:"active_jobs_count"`
	FailedJobsCount        int `json:"failed_jobs_count"`
}

type taxonomyDistributionItem struct {
	Label               string `json:"label"`
	EngineCount         int    `json:"engine_count"`
	HumanCorrectedCount int    `json:"human_corrected_count"`
}

type reviewDecisionTotals struct {
	Approved  int `json:"approved"`
	Corrected int `json:"corrected"`
	Rejected  int `json:"rejected"`
}

type dailyActivityPoint struct {
	Date                   string `json:"date"`
	JobsCreated            int    `json:"jobs_created"`
	CompletedAnalyses      int    `json:"completed_analyses"`
	ReviewRequiredAnalyses int    `json:"review_required_analyses"`
	HumanReviews           int    `json:"human_reviews"`
}

type overviewResponse struct {
	WindowDays           int                        `json:"window_days"`
	Totals               overviewTotals             `json:"totals"`
	TaxonomyDistribution []taxonomyDistributionItem `json:"taxonomy_distribution"`
	ReviewDecisions      reviewDecisionTotals       `json:"review_decisions"`
	DailySeries          []dailyActivityPoint       `json:"daily_series"`
}

type profileBudgetSummary struct {
	ProfileID          string    `json:"profile_id"`
	Currency           string    `json:"currency"`
	BudgetLimit        float64   `json:"budget_limit"`
	PerCallCap         float64   `json:"per_call_cap"`
	Spent              float64   `json:"spent"`
	Held               float64   `json:"held"`
	Remaining          float64   `json:"remaining"`
	Overrun            bool      `json:"overrun"`
	RateCardVersion    string    `json:"rate_card_version"`
	ProfileFingerprint *string   `json:"profile_fingerprint"`
	UpdatedAt          time.Time `json:"updated_at"`
}

type inferenceOperationsSummary struct {
	Currency                 *string  `json:"currency"`
	SettledCalls             int      `json:"settled_calls"`
	InFlightCalls            int      `json:"in_flight_calls"`
	UnknownCalls             int      `json:"unknown_calls"`
	TotalCalls               int      `json:"total_calls"`
	TotalSpent               float64  `json:"total_spent"`
	TotalHeld                float64  `json:"total_held"`
	CacheEntries             int      `json:"cache_entries"`
	CompletedAnalyses        int      `json:"completed_analyses"`
	CostPerCompletedAnalysis *float64 `json:"cost_per_completed_analysis"`
}

type jobStateCounts struct {
	Queued    int `json:"queued"`
	Running   int `json:"running"`
	Succeeded int `json:"succeeded"`
	Failed    int `json:"failed"`
}

type jobOutcomeCounts struct {
	Completed      int `json:"completed"`
	ReviewRequired int `json:"review_required"`
	RetryableError int `json:"retryable_error"`
	TerminalError  int `json:"terminal_error"`
	LeaseExpired   int `json:"lease_expired"`
}

type jobErrorCount struct {
	ErrorCode string `json:"error_code"`
	Count     int    `json:"count"`
}

type jobReliabilitySummary struct {
	TotalJobs     int              `json:"total_jobs"`
	TotalAttempts int              `json:"total_attempts"`
	RetriedJobs   int              `json:"retried_jobs"`
	RetryRate     float64          `json:"retry_rate"`
	States        jobStateCounts   `json:"states"`
	Outcomes      jobOutcomeCounts `json:"outcomes"`
	TopErrors     []jobErrorCount  `json:"top_errors"`
}

type engineVersionUsage struct {
	ProfileID           string `json:"profile_id"`
	GraphVersion        string `json:"graph_version"`
	PromptVersion       string `json:"prompt_version"`
	CompletedCount      int    `json:"completed_count"`
	ReviewRequiredCount int    `json:"review_required_count"`
	TotalCount          int    `json:"total_count"`
}

type aiOperationsResponse struct {
	ProfileID         *string                    `json:"profile_id"`
	AvailableProfiles []string                   `json:"available_profiles"`
	Budgets           []profileBudgetSummary     `json:"budgets"`
	InferenceSummary  inferenceOperationsSummary `json:"inference_summary"`
	JobReliability    jobReliabilitySummary      `json:"job_reliability"`
	EngineVersions    []engineVersionUsage       `json:"engine_versions"`
}

func (input *analysisInput) UnmarshalJSON(body []byte) error {
	type wire analysisInput
	var decoded wire
	if err := decodeStrictJSON(body, &decoded, "schema_version", "report_id", "group_id", "narrative_version", "narrative_sha256", "narrative"); err != nil {
		return err
	}
	*input = analysisInput(decoded)
	return nil
}

func (input *importRequest) UnmarshalJSON(body []byte) error {
	type wire importRequest
	var decoded wire
	if err := decodeStrictJSON(body, &decoded, "acn", "source_revision", "input"); err != nil {
		return err
	}
	*input = importRequest(decoded)
	return nil
}

func (input *scheduleRequest) UnmarshalJSON(body []byte) error {
	type wire scheduleRequest
	var decoded wire
	if err := decodeStrictJSON(body, &decoded, "narrative_version", "profile_id"); err != nil {
		return err
	}
	*input = scheduleRequest(decoded)
	return nil
}

func (input *createHumanReviewRequest) UnmarshalJSON(body []byte) error {
	type wire createHumanReviewRequest
	var decoded wire
	if err := decodeStrictJSON(body, &decoded, "decision", "corrected_label", "justification", "reviewer_id"); err != nil {
		return err
	}
	*input = createHumanReviewRequest(decoded)
	return nil
}
