package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"net/url"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"unicode/utf8"
)

const (
	analysisInputSchemaVersion = "analysis-input.v1"
	defaultListLimit           = 50
	maxListLimit               = 100
	maxExcerptRunes            = 240
	defaultOverviewDays        = 30
	minOverviewDays            = 1
	maxOverviewDays            = 365
)

var (
	acnPattern        = regexp.MustCompile(`^[0-9]+$`)
	hashPattern       = regexp.MustCompile(`^[0-9a-f]{64}$`)
	uuidPattern       = regexp.MustCompile(`(?i)^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)
	validJobStates    = []string{"queued", "running", "succeeded", "failed"}
	validAnalyses     = []string{"completed", "review_required", "none"}
	validReviewStates = []string{"pending", "reviewed", "all"}
	validDecisions    = []string{"approved", "corrected", "rejected"}
	validTaxonomy     = []string{
		"Human Factors",
		"Aircraft",
		"Procedure",
		"Company Policy",
		"Documentation",
		"Parts and Tools",
		"Other Operations",
	}
)

func validateImport(request importRequest) error {
	if !acnPattern.MatchString(request.ACN) || !validText(request.SourceRevision) {
		return errors.New("acn and source_revision are required")
	}
	return validateAnalysisInput(request.Input)
}

func validateAnalysisInput(input analysisInput) error {
	if err := validateSchemaVersion(input.SchemaVersion); err != nil {
		return err
	}
	if !validText(input.ReportID) || !validText(input.GroupID) || !validText(input.NarrativeVersion) || !validText(input.Narrative) {
		return errors.New("input does not satisfy analysis-input.v1")
	}
	if !hashPattern.MatchString(input.NarrativeSHA256) {
		return errors.New("narrative_sha256 must be a lowercase SHA-256 digest")
	}
	if !matchesSHA256(input.Narrative, input.NarrativeSHA256) {
		return errors.New("narrative_sha256 does not match narrative")
	}
	return nil
}

func validateSchemaVersion(raw json.RawMessage) error {
	if len(raw) == 0 {
		return nil
	}
	var schemaVersion string
	if err := json.Unmarshal(raw, &schemaVersion); err != nil || schemaVersion != analysisInputSchemaVersion {
		return errors.New("schema_version must be analysis-input.v1")
	}
	return nil
}

func validateSchedule(reportID string, request scheduleRequest) error {
	if !validText(reportID) {
		return errors.New("report_id is required")
	}
	if !validText(request.NarrativeVersion) || !validText(request.ProfileID) {
		return errors.New("narrative_version and profile_id are required")
	}
	return nil
}

func parseUUID(raw string) (string, bool) {
	if !uuidPattern.MatchString(raw) {
		return "", false
	}
	return strings.ToLower(raw), true
}

func matchesSHA256(content string, expectedHex string) bool {
	digest := sha256.Sum256([]byte(content))
	return expectedHex == hex.EncodeToString(digest[:])
}

func validText(text string) bool {
	return strings.TrimSpace(text) != "" && utf8.ValidString(text) && !strings.ContainsRune(text, '\x00')
}

func validOptionalQueryText(text string) bool {
	return utf8.ValidString(text) && !strings.ContainsRune(text, '\x00')
}

func validateCreateReview(request createHumanReviewRequest) error {
	if !slices.Contains(validDecisions, request.Decision) {
		return errors.New("decision must be approved, corrected, or rejected")
	}
	if request.Decision == "corrected" {
		if request.CorrectedLabel == nil || !slices.Contains(validTaxonomy, *request.CorrectedLabel) {
			return errors.New("corrected_label must be a valid taxonomy label when decision is corrected")
		}
	} else if request.CorrectedLabel != nil {
		return errors.New("corrected_label must be null or omitted unless decision is corrected")
	}
	if !validText(request.Justification) {
		return errors.New("justification is required")
	}
	if !validText(request.ReviewerID) {
		return errors.New("reviewer_id is required")
	}
	return nil
}

func parseIncidentFilter(values url.Values) (incidentFilter, error) {
	query := values.Get("q")
	if !validOptionalQueryText(query) {
		return incidentFilter{}, errors.New("q must be valid UTF-8 text")
	}
	jobState := strings.TrimSpace(values.Get("job_state"))
	if jobState != "" && !slices.Contains(validJobStates, jobState) {
		return incidentFilter{}, errors.New("job_state must be queued, running, succeeded, or failed")
	}
	analysisStatus := strings.TrimSpace(values.Get("analysis_status"))
	if analysisStatus != "" && !slices.Contains(validAnalyses, analysisStatus) {
		return incidentFilter{}, errors.New("analysis_status must be completed, review_required, or none")
	}
	reviewState := strings.TrimSpace(values.Get("review_state"))
	if reviewState == "" {
		reviewState = "all"
	} else if !slices.Contains(validReviewStates, reviewState) {
		return incidentFilter{}, errors.New("review_state must be pending, reviewed, or all")
	}
	limit, err := parseListLimit(values.Get("limit"))
	if err != nil {
		return incidentFilter{}, err
	}
	return incidentFilter{
		Query:          strings.TrimSpace(query),
		JobState:       jobState,
		AnalysisStatus: analysisStatus,
		ReviewState:    reviewState,
		Limit:          limit,
	}, nil
}

func parseReviewQueueFilter(values url.Values) (reviewQueueFilter, error) {
	status := strings.TrimSpace(values.Get("status"))
	if status == "" {
		status = "pending"
	} else if !slices.Contains(validReviewStates, status) {
		return reviewQueueFilter{}, errors.New("status must be pending, reviewed, or all")
	}
	limit, err := parseListLimit(values.Get("limit"))
	if err != nil {
		return reviewQueueFilter{}, err
	}
	offset, err := parseListOffset(values.Get("offset"))
	if err != nil {
		return reviewQueueFilter{}, err
	}
	return reviewQueueFilter{
		Status: status,
		Limit:  limit,
		Offset: offset,
	}, nil
}

func parseListLimit(raw string) (int, error) {
	trimmed := strings.TrimSpace(raw)
	if trimmed == "" {
		return defaultListLimit, nil
	}
	parsed, err := strconv.Atoi(trimmed)
	if err != nil || parsed < 1 || parsed > maxListLimit {
		return 0, errors.New("limit must be an integer between 1 and 100")
	}
	return parsed, nil
}

func parseListOffset(raw string) (int, error) {
	trimmed := strings.TrimSpace(raw)
	if trimmed == "" {
		return 0, nil
	}
	parsed, err := strconv.Atoi(trimmed)
	if err != nil || parsed < 0 {
		return 0, errors.New("offset must be a non-negative integer")
	}
	return parsed, nil
}

func parseOverviewDays(values url.Values) (int, error) {
	trimmed := strings.TrimSpace(values.Get("days"))
	if trimmed == "" {
		return defaultOverviewDays, nil
	}
	parsed, err := strconv.Atoi(trimmed)
	if err != nil || parsed < minOverviewDays || parsed > maxOverviewDays {
		return 0, errors.New("days must be an integer between 1 and 365")
	}
	return parsed, nil
}

func parseOptionalProfileID(values url.Values) (string, error) {
	raw := values.Get("profile_id")
	if !validOptionalQueryText(raw) {
		return "", errors.New("profile_id must be valid UTF-8 text")
	}
	return strings.TrimSpace(raw), nil
}

func buildNarrativeExcerpt(narrative string, maxRunes int) string {
	trimmed := strings.TrimSpace(narrative)
	if maxRunes <= 0 || trimmed == "" {
		return ""
	}
	runes := []rune(trimmed)
	if len(runes) <= maxRunes {
		return trimmed
	}
	return strings.TrimSpace(string(runes[:maxRunes]))
}
