package main

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

type testStore struct {
	pingError       error
	importCreated   bool
	importError     error
	scheduleCreated bool
	scheduleError   error
	jobError        error
	analysisError   error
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

func (s testStore) GetJob(context.Context, string) (job, error) {
	return job{}, s.jobError
}

func (s testStore) GetAnalysis(context.Context, string, string) (publishedAnalysis, error) {
	return publishedAnalysis{}, s.analysisError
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
