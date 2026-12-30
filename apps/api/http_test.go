package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

type testStore struct {
	pingError             error
	importCreated         bool
	importError           error
	scheduleCreated       bool
	scheduleError         error
	jobError              error
	analysisError         error
	seenJobID             *string
	seenAnalysisVer       *string
	profiles              []analysisProfile
	profilesError         error
	incidents             incidentList
	incidentsError        error
	seenIncidentFilter    *incidentFilter
	incidentDetail        incidentDetail
	incidentDetailError   error
	seenIncidentReportID  *string
	reviewQueue           reviewQueueList
	reviewQueueError      error
	seenReviewQueueFilter *reviewQueueFilter
	createdReview         humanReview
	createReviewError     error
	seenCreateReportID    *string
	seenCreateAnalysisVer *string
	seenCreateRequest     *createHumanReviewRequest
	reviews               []humanReview
	listReviewsError      error
	seenListReportID      *string
	seenListAnalysisVer   *string
	overview              overviewResponse
	overviewError         error
	seenOverviewDays      *int
	aiOperations          aiOperationsResponse
	aiOperationsError     error
	seenAiProfileID       *string
}

func (s testStore) Ping(context.Context) error {
	return s.pingError
}

func (s testStore) Import(_ context.Context, request importRequest) (narrativeVersion, bool, error) {
	return narrativeVersion{ReportID: request.Input.ReportID, NarrativeVersion: request.Input.NarrativeVersion, NarrativeSHA256: request.Input.NarrativeSHA256}, s.importCreated, s.importError
}

func (s testStore) Schedule(_ context.Context, reportID string, request scheduleRequest) (job, bool, error) {
	now := time.Date(2026, 12, 28, 0, 0, 0, 0, time.UTC)
	return job{JobID: "123e4567-e89b-12d3-a456-426614174000", ReportID: reportID, NarrativeVersion: request.NarrativeVersion, ProfileID: request.ProfileID, State: "queued", MaxAttempts: 3, CreatedAt: now, UpdatedAt: now, AvailableAt: now}, s.scheduleCreated, s.scheduleError
}

func (s testStore) GetJob(_ context.Context, jobID string) (job, error) {
	if s.seenJobID != nil {
		*s.seenJobID = jobID
	}
	if s.jobError != nil {
		return job{}, s.jobError
	}
	now := time.Date(2026, 12, 28, 0, 0, 0, 0, time.UTC)
	return job{JobID: jobID, ReportID: "report-1", NarrativeVersion: "v1", ProfileID: "default", State: "queued", MaxAttempts: 3, CreatedAt: now, UpdatedAt: now, AvailableAt: now}, nil
}

func (s testStore) GetAnalysis(_ context.Context, _ string, analysisVersion string) (publishedAnalysis, error) {
	if s.seenAnalysisVer != nil {
		*s.seenAnalysisVer = analysisVersion
	}
	if s.analysisError != nil {
		return publishedAnalysis{}, s.analysisError
	}
	return publishedAnalysis{
		JobID:           "123e4567-e89b-12d3-a456-426614174000",
		AnalysisVersion: analysisVersion,
		Result:          json.RawMessage(`{"status":"completed"}`),
	}, nil
}

func (s testStore) ListAnalysisProfiles(context.Context) ([]analysisProfile, error) {
	if s.profilesError != nil {
		return nil, s.profilesError
	}
	return s.profiles, nil
}

func (s testStore) ListIncidents(_ context.Context, filter incidentFilter) (incidentList, error) {
	if s.seenIncidentFilter != nil {
		*s.seenIncidentFilter = filter
	}
	if s.incidentsError != nil {
		return incidentList{}, s.incidentsError
	}
	return s.incidents, nil
}

func (s testStore) GetIncident(_ context.Context, reportID string) (incidentDetail, error) {
	if s.seenIncidentReportID != nil {
		*s.seenIncidentReportID = reportID
	}
	if s.incidentDetailError != nil {
		return incidentDetail{}, s.incidentDetailError
	}
	return s.incidentDetail, nil
}

func (s testStore) ListReviewQueue(_ context.Context, filter reviewQueueFilter) (reviewQueueList, error) {
	if s.seenReviewQueueFilter != nil {
		*s.seenReviewQueueFilter = filter
	}
	if s.reviewQueueError != nil {
		return reviewQueueList{}, s.reviewQueueError
	}
	return s.reviewQueue, nil
}

func (s testStore) CreateReview(_ context.Context, reportID string, analysisVersion string, request createHumanReviewRequest) (humanReview, error) {
	if s.seenCreateReportID != nil {
		*s.seenCreateReportID = reportID
	}
	if s.seenCreateAnalysisVer != nil {
		*s.seenCreateAnalysisVer = analysisVersion
	}
	if s.seenCreateRequest != nil {
		*s.seenCreateRequest = request
	}
	if s.createReviewError != nil {
		return humanReview{}, s.createReviewError
	}
	if s.createdReview.ReviewID != "" {
		return s.createdReview, nil
	}
	now := time.Date(2026, 12, 29, 12, 0, 0, 0, time.UTC)
	return humanReview{
		ReviewID:        "223e4567-e89b-12d3-a456-426614174000",
		ReportID:        reportID,
		AnalysisVersion: analysisVersion,
		Decision:        request.Decision,
		CorrectedLabel:  request.CorrectedLabel,
		Justification:   request.Justification,
		ReviewerID:      request.ReviewerID,
		CreatedAt:       now,
	}, nil
}

func (s testStore) ListReviews(_ context.Context, reportID string, analysisVersion string) ([]humanReview, error) {
	if s.seenListReportID != nil {
		*s.seenListReportID = reportID
	}
	if s.seenListAnalysisVer != nil {
		*s.seenListAnalysisVer = analysisVersion
	}
	if s.listReviewsError != nil {
		return nil, s.listReviewsError
	}
	return s.reviews, nil
}

func (s testStore) GetOverview(_ context.Context, windowDays int) (overviewResponse, error) {
	if s.seenOverviewDays != nil {
		*s.seenOverviewDays = windowDays
	}
	if s.overviewError != nil {
		return overviewResponse{}, s.overviewError
	}
	return s.overview, nil
}

func (s testStore) GetAiOperations(_ context.Context, profileID string) (aiOperationsResponse, error) {
	if s.seenAiProfileID != nil {
		*s.seenAiProfileID = profileID
	}
	if s.aiOperationsError != nil {
		return aiOperationsResponse{}, s.aiOperationsError
	}
	return s.aiOperations, nil
}

func TestImportASRSReturnsCreatedAndDuplicateStatuses(t *testing.T) {
	body := `{"acn":"1000001","source_revision":"rev-1","input":{"schema_version":"analysis-input.v1","report_id":"report-1","group_id":"group-1","narrative_version":"v1","narrative_sha256":"059844533ddaf89bc1113c3f788e27354d7f63cfacc831e16ad92c7f725d242f","narrative":"Painel solto."}}`
	for _, scenario := range []struct {
		name    string
		created bool
		status  int
	}{{"created", true, http.StatusCreated}, {"existing", false, http.StatusOK}} {
		t.Run(scenario.name, func(t *testing.T) {
			handler := (api{store: testStore{importCreated: scenario.created}}).routes()
			request := httptest.NewRequest(http.MethodPost, "/v1/imports/asrs", strings.NewReader(body))
			request.Header.Set("Content-Type", "application/json")
			response := httptest.NewRecorder()
			handler.ServeHTTP(response, request)
			if response.Code != scenario.status {
				t.Fatalf("status = %d, want %d: %s", response.Code, scenario.status, response.Body.String())
			}
		})
	}
}

func TestImportASRSRejectsUnknownFields(t *testing.T) {
	request := httptest.NewRequest(http.MethodPost, "/v1/imports/asrs", strings.NewReader(`{"unexpected":true}`))
	request.Header.Set("Content-Type", "application/json")
	response := httptest.NewRecorder()
	(api{store: testStore{}}).routes().ServeHTTP(response, request)
	if response.Code != http.StatusBadRequest {
		t.Fatalf("status = %d, want %d", response.Code, http.StatusBadRequest)
	}
	var body map[string]string
	if err := json.Unmarshal(response.Body.Bytes(), &body); err != nil || body["error"] == "" {
		t.Fatalf("response must use the error envelope: %s", response.Body.String())
	}
}

func TestImportASRSRejectsCaseInsensitiveFieldAlias(t *testing.T) {
	request := httptest.NewRequest(http.MethodPost, "/v1/imports/asrs", strings.NewReader(`{"ACN":"1000001"}`))
	request.Header.Set("Content-Type", "application/json")
	response := httptest.NewRecorder()
	(api{store: testStore{}}).routes().ServeHTTP(response, request)
	if response.Code != http.StatusBadRequest {
		t.Fatalf("status = %d, want %d", response.Code, http.StatusBadRequest)
	}
}

func TestImportASRSRejectsInvalidUnicodeEscape(t *testing.T) {
	body := `{"acn":"1000001","source_revision":"rev-1","input":{"report_id":"report-1","group_id":"group-1","narrative_version":"v1","narrative_sha256":"0000000000000000000000000000000000000000000000000000000000000000","narrative":"\ud800"}}`
	request := httptest.NewRequest(http.MethodPost, "/v1/imports/asrs", strings.NewReader(body))
	request.Header.Set("Content-Type", "application/json")
	response := httptest.NewRecorder()
	(api{store: testStore{}}).routes().ServeHTTP(response, request)
	if response.Code != http.StatusBadRequest {
		t.Fatalf("status = %d, want %d", response.Code, http.StatusBadRequest)
	}
}

func TestScheduleReturnsAcceptedAndExistingStatuses(t *testing.T) {
	for _, scenario := range []struct {
		name    string
		created bool
		status  int
	}{{"created", true, http.StatusAccepted}, {"existing", false, http.StatusOK}} {
		t.Run(scenario.name, func(t *testing.T) {
			handler := (api{store: testStore{scheduleCreated: scenario.created}}).routes()
			request := httptest.NewRequest(http.MethodPost, "/v1/reports/report-1/analysis-jobs", strings.NewReader(`{"narrative_version":"v1","profile_id":"default"}`))
			request.Header.Set("Content-Type", "application/json")
			response := httptest.NewRecorder()
			handler.ServeHTTP(response, request)
			if response.Code != scenario.status {
				t.Fatalf("status = %d, want %d", response.Code, scenario.status)
			}
		})
	}
}

func TestHealthReturnsServiceUnavailableWhenDatabaseIsUnavailable(t *testing.T) {
	handler := (api{store: testStore{pingError: ErrConflict}}).routes()
	response := httptest.NewRecorder()
	handler.ServeHTTP(response, httptest.NewRequest(http.MethodGet, "/healthz", nil))
	if response.Code != http.StatusServiceUnavailable {
		t.Fatalf("status = %d, want %d", response.Code, http.StatusServiceUnavailable)
	}
}

func TestHealthReturnsOKWhenDatabaseIsAvailable(t *testing.T) {
	handler := (api{store: testStore{}}).routes()
	response := httptest.NewRecorder()
	handler.ServeHTTP(response, httptest.NewRequest(http.MethodGet, "/healthz", nil))
	if response.Code != http.StatusOK {
		t.Fatalf("status = %d, want %d", response.Code, http.StatusOK)
	}
}

func TestImportASRSRejectsInvalidMediaTypeOversizedUTF8AndTrailingJSON(t *testing.T) {
	handler := (api{store: testStore{}}).routes()

	t.Run("unsupported media type", func(t *testing.T) {
		request := httptest.NewRequest(http.MethodPost, "/v1/imports/asrs", strings.NewReader(`{}`))
		request.Header.Set("Content-Type", "text/plain")
		response := httptest.NewRecorder()
		handler.ServeHTTP(response, request)
		if response.Code != http.StatusUnsupportedMediaType {
			t.Fatalf("status = %d, want %d", response.Code, http.StatusUnsupportedMediaType)
		}
	})

	t.Run("oversized body", func(t *testing.T) {
		oversized := bytes.Repeat([]byte("a"), maxBodyBytes+1)
		request := httptest.NewRequest(http.MethodPost, "/v1/imports/asrs", bytes.NewReader(oversized))
		request.Header.Set("Content-Type", "application/json")
		response := httptest.NewRecorder()
		handler.ServeHTTP(response, request)
		if response.Code != http.StatusRequestEntityTooLarge {
			t.Fatalf("status = %d, want %d", response.Code, http.StatusRequestEntityTooLarge)
		}
	})

	t.Run("invalid utf8", func(t *testing.T) {
		request := httptest.NewRequest(http.MethodPost, "/v1/imports/asrs", bytes.NewReader([]byte{0xff, 0xfe}))
		request.Header.Set("Content-Type", "application/json")
		response := httptest.NewRecorder()
		handler.ServeHTTP(response, request)
		if response.Code != http.StatusBadRequest {
			t.Fatalf("status = %d, want %d", response.Code, http.StatusBadRequest)
		}
	})

	t.Run("trailing json value", func(t *testing.T) {
		request := httptest.NewRequest(http.MethodPost, "/v1/imports/asrs", strings.NewReader(`{}{}`))
		request.Header.Set("Content-Type", "application/json")
		response := httptest.NewRecorder()
		handler.ServeHTTP(response, request)
		if response.Code != http.StatusBadRequest {
			t.Fatalf("status = %d, want %d", response.Code, http.StatusBadRequest)
		}
	})
}

func TestImportASRSMapsStoreErrors(t *testing.T) {
	validBody := `{"acn":"1000001","source_revision":"rev-1","input":{"schema_version":"analysis-input.v1","report_id":"report-1","group_id":"group-1","narrative_version":"v1","narrative_sha256":"059844533ddaf89bc1113c3f788e27354d7f63cfacc831e16ad92c7f725d242f","narrative":"Painel solto."}}`
	for _, scenario := range []struct {
		name   string
		err    error
		status int
	}{
		{"conflict", ErrConflict, http.StatusConflict},
		{"internal", errors.New("boom"), http.StatusInternalServerError},
	} {
		t.Run(scenario.name, func(t *testing.T) {
			handler := (api{store: testStore{importError: scenario.err}}).routes()
			request := httptest.NewRequest(http.MethodPost, "/v1/imports/asrs", strings.NewReader(validBody))
			request.Header.Set("Content-Type", "application/json")
			response := httptest.NewRecorder()
			handler.ServeHTTP(response, request)
			if response.Code != scenario.status {
				t.Fatalf("status = %d, want %d", response.Code, scenario.status)
			}
		})
	}
}

func TestScheduleValidationAndErrors(t *testing.T) {
	t.Run("missing fields", func(t *testing.T) {
		handler := (api{store: testStore{}}).routes()
		request := httptest.NewRequest(http.MethodPost, "/v1/reports/report-1/analysis-jobs", strings.NewReader(`{"narrative_version":"v1"}`))
		request.Header.Set("Content-Type", "application/json")
		response := httptest.NewRecorder()
		handler.ServeHTTP(response, request)
		if response.Code != http.StatusBadRequest {
			t.Fatalf("status = %d, want %d", response.Code, http.StatusBadRequest)
		}
	})

	t.Run("not found", func(t *testing.T) {
		handler := (api{store: testStore{scheduleError: ErrNotFound}}).routes()
		request := httptest.NewRequest(http.MethodPost, "/v1/reports/report-1/analysis-jobs", strings.NewReader(`{"narrative_version":"v1","profile_id":"default"}`))
		request.Header.Set("Content-Type", "application/json")
		response := httptest.NewRecorder()
		handler.ServeHTTP(response, request)
		if response.Code != http.StatusNotFound {
			t.Fatalf("status = %d, want %d", response.Code, http.StatusNotFound)
		}
	})
}

func TestGetJobNormalizesUUIDAndMapsErrors(t *testing.T) {
	var seen string
	handler := (api{store: testStore{seenJobID: &seen}}).routes()
	response := httptest.NewRecorder()
	handler.ServeHTTP(response, httptest.NewRequest(http.MethodGet, "/v1/analysis-jobs/123E4567-E89B-12D3-A456-426614174000", nil))
	if response.Code != http.StatusOK {
		t.Fatalf("status = %d, want %d", response.Code, http.StatusOK)
	}
	if seen != "123e4567-e89b-12d3-a456-426614174000" {
		t.Fatalf("seen job_id = %q, want lowercase uuid", seen)
	}

	invalidResponse := httptest.NewRecorder()
	handler.ServeHTTP(invalidResponse, httptest.NewRequest(http.MethodGet, "/v1/analysis-jobs/not-a-uuid", nil))
	if invalidResponse.Code != http.StatusBadRequest {
		t.Fatalf("status = %d, want %d", invalidResponse.Code, http.StatusBadRequest)
	}

	notFoundHandler := (api{store: testStore{jobError: ErrNotFound}}).routes()
	notFoundResponse := httptest.NewRecorder()
	notFoundHandler.ServeHTTP(notFoundResponse, httptest.NewRequest(http.MethodGet, "/v1/analysis-jobs/123e4567-e89b-12d3-a456-426614174000", nil))
	if notFoundResponse.Code != http.StatusNotFound {
		t.Fatalf("status = %d, want %d", notFoundResponse.Code, http.StatusNotFound)
	}
}

func TestGetAnalysisNormalizesUUIDAndMapsErrors(t *testing.T) {
	var seen string
	handler := (api{store: testStore{seenAnalysisVer: &seen}}).routes()
	response := httptest.NewRecorder()
	handler.ServeHTTP(response, httptest.NewRequest(http.MethodGet, "/v1/reports/report-1/analyses/123E4567-E89B-12D3-A456-426614174000", nil))
	if response.Code != http.StatusOK {
		t.Fatalf("status = %d, want %d", response.Code, http.StatusOK)
	}
	if seen != "123e4567-e89b-12d3-a456-426614174000" {
		t.Fatalf("seen analysis_version = %q, want lowercase uuid", seen)
	}

	invalidResponse := httptest.NewRecorder()
	handler.ServeHTTP(invalidResponse, httptest.NewRequest(http.MethodGet, "/v1/reports/report-1/analyses/bad", nil))
	if invalidResponse.Code != http.StatusBadRequest {
		t.Fatalf("status = %d, want %d", invalidResponse.Code, http.StatusBadRequest)
	}

	notFoundHandler := (api{store: testStore{analysisError: ErrNotFound}}).routes()
	notFoundResponse := httptest.NewRecorder()
	notFoundHandler.ServeHTTP(notFoundResponse, httptest.NewRequest(http.MethodGet, "/v1/reports/report-1/analyses/123e4567-e89b-12d3-a456-426614174000", nil))
	if notFoundResponse.Code != http.StatusNotFound {
		t.Fatalf("status = %d, want %d", notFoundResponse.Code, http.StatusNotFound)
	}
}
