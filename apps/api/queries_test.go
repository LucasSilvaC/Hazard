package main

import (
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
	"unicode/utf8"
)

func TestListAnalysisProfilesEndpoint(t *testing.T) {
	t.Run("returns empty array when no profiles exist", func(t *testing.T) {
		rec := httptest.NewRecorder()
		(api{store: testStore{}}).routes().ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/v1/analysis-profiles", nil))
		if rec.Code != http.StatusOK {
			t.Fatalf("status = %d, want %d", rec.Code, http.StatusOK)
		}
		if strings.TrimSpace(rec.Body.String()) != `{"items":[]}` {
			t.Fatalf("body = %s, want {\"items\":[]}", rec.Body.String())
		}
	})

	t.Run("returns profiles with expected json fields", func(t *testing.T) {
		handler := (api{store: testStore{
			profiles: []analysisProfile{
				{ProfileID: "deterministic.v1", MaxAttempts: 3, LeaseSeconds: 30, RetryDelaySeconds: 1},
			},
		}}).routes()
		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/v1/analysis-profiles", nil))
		if rec.Code != http.StatusOK {
			t.Fatalf("status = %d, want %d", rec.Code, http.StatusOK)
		}
		var payload map[string][]map[string]any
		if err := json.Unmarshal(rec.Body.Bytes(), &payload); err != nil {
			t.Fatalf("unmarshal failed: %v", err)
		}
		if len(payload["items"]) != 1 || payload["items"][0]["profile_id"] != "deterministic.v1" {
			t.Fatalf("unexpected payload: %s", rec.Body.String())
		}
	})

	t.Run("maps store error to 500", func(t *testing.T) {
		rec := httptest.NewRecorder()
		(api{store: testStore{profilesError: errors.New("boom")}}).routes().ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/v1/analysis-profiles", nil))
		if rec.Code != http.StatusInternalServerError {
			t.Fatalf("status = %d, want %d", rec.Code, http.StatusInternalServerError)
		}
	})
}

func TestListIncidentsEndpointFiltersAndEmptyEnvelope(t *testing.T) {
	t.Run("defaults and empty array", func(t *testing.T) {
		var seen incidentFilter
		handler := (api{store: testStore{seenIncidentFilter: &seen}}).routes()
		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/v1/incidents", nil))
		if rec.Code != http.StatusOK {
			t.Fatalf("status = %d, want %d", rec.Code, http.StatusOK)
		}
		if seen.Limit != 50 || seen.ReviewState != "all" || seen.Query != "" || seen.JobState != "" || seen.AnalysisStatus != "" {
			t.Fatalf("unexpected default filter: %+v", seen)
		}
		if strings.TrimSpace(rec.Body.String()) != `{"items":[],"total":0}` {
			t.Fatalf("body = %s, want {\"items\":[],\"total\":0}", rec.Body.String())
		}
	})

	t.Run("forwards valid filters", func(t *testing.T) {
		var seen incidentFilter
		handler := (api{store: testStore{seenIncidentFilter: &seen}}).routes()
		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(
			http.MethodGet,
			"/v1/incidents?q=100001&job_state=succeeded&analysis_status=review_required&review_state=pending&limit=25",
			nil,
		))
		if rec.Code != http.StatusOK {
			t.Fatalf("status = %d, want %d", rec.Code, http.StatusOK)
		}
		if seen.Query != "100001" || seen.JobState != "succeeded" || seen.AnalysisStatus != "review_required" || seen.ReviewState != "pending" || seen.Limit != 25 {
			t.Fatalf("unexpected filter: %+v", seen)
		}
	})

	t.Run("rejects invalid filter values with 400", func(t *testing.T) {
		handler := (api{store: testStore{}}).routes()
		for _, target := range []string{
			"/v1/incidents?job_state=cancelled",
			"/v1/incidents?analysis_status=technical_failure",
			"/v1/incidents?review_state=unknown",
			"/v1/incidents?limit=0",
			"/v1/incidents?limit=101",
			"/v1/incidents?limit=abc",
		} {
			rec := httptest.NewRecorder()
			handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, target, nil))
			if rec.Code != http.StatusBadRequest {
				t.Fatalf("target %s status = %d, want %d", target, rec.Code, http.StatusBadRequest)
			}
		}
	})
}

func TestGetIncidentEndpointNormalizesEmptySlicesAndMapsErrors(t *testing.T) {
	t.Run("returns empty slices instead of nulls", func(t *testing.T) {
		var seenReportID string
		now := time.Date(2026, 12, 29, 11, 0, 0, 0, time.UTC)
		handler := (api{store: testStore{
			seenIncidentReportID: &seenReportID,
			incidentDetail: incidentDetail{
				ReportID: "report-9",
				ACN:      "1000009",
				Analyses: []publishedAnalysisDetail{
					{
						JobID:            "123e4567-e89b-12d3-a456-426614174000",
						AnalysisVersion:  "223e4567-e89b-12d3-a456-426614174000",
						NarrativeVersion: "v1",
						ProfileID:        "deterministic.v1",
						CreatedAt:        now,
						Result:           json.RawMessage(`{"status":"completed"}`),
					},
				},
			},
		}}).routes()

		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/v1/incidents/report-9", nil))
		if rec.Code != http.StatusOK {
			t.Fatalf("status = %d, want %d", rec.Code, http.StatusOK)
		}
		if seenReportID != "report-9" {
			t.Fatalf("seenReportID = %q, want report-9", seenReportID)
		}
		body := rec.Body.String()
		for _, expected := range []string{`"narratives":[]`, `"jobs":[]`, `"reviews":[]`} {
			if !strings.Contains(body, expected) {
				t.Fatalf("expected %s in response body: %s", expected, body)
			}
		}
	})

	t.Run("maps invalid report_id and not found", func(t *testing.T) {
		blankRec := httptest.NewRecorder()
		(api{store: testStore{}}).routes().ServeHTTP(blankRec, httptest.NewRequest(http.MethodGet, "/v1/incidents/%20%20", nil))
		if blankRec.Code != http.StatusBadRequest {
			t.Fatalf("blank report_id status = %d, want %d", blankRec.Code, http.StatusBadRequest)
		}

		notFoundRec := httptest.NewRecorder()
		(api{store: testStore{incidentDetailError: ErrNotFound}}).routes().ServeHTTP(notFoundRec, httptest.NewRequest(http.MethodGet, "/v1/incidents/missing", nil))
		if notFoundRec.Code != http.StatusNotFound {
			t.Fatalf("not found status = %d, want %d", notFoundRec.Code, http.StatusNotFound)
		}
	})
}

func TestListReviewQueueEndpointFiltersAndNormalization(t *testing.T) {
	t.Run("defaults status to pending and limit to 50", func(t *testing.T) {
		var seen reviewQueueFilter
		handler := (api{store: testStore{seenReviewQueueFilter: &seen}}).routes()
		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/v1/review-queue", nil))
		if rec.Code != http.StatusOK {
			t.Fatalf("status = %d, want %d", rec.Code, http.StatusOK)
		}
		if seen.Status != "pending" || seen.Limit != 50 || seen.Offset != 0 {
			t.Fatalf("unexpected filter: %+v", seen)
		}
		if strings.TrimSpace(rec.Body.String()) != `{"items":[],"total":0}` {
			t.Fatalf("body = %s, want {\"items\":[],\"total\":0}", rec.Body.String())
		}
	})

	t.Run("forwards limit and offset for pagination", func(t *testing.T) {
		var seen reviewQueueFilter
		handler := (api{store: testStore{seenReviewQueueFilter: &seen}}).routes()
		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/v1/review-queue?status=all&limit=20&offset=40", nil))
		if rec.Code != http.StatusOK {
			t.Fatalf("status = %d, want %d", rec.Code, http.StatusOK)
		}
		if seen.Status != "all" || seen.Limit != 20 || seen.Offset != 40 {
			t.Fatalf("unexpected filter: %+v", seen)
		}
	})

	t.Run("normalizes nil review_reasons to empty array", func(t *testing.T) {
		now := time.Date(2026, 12, 29, 11, 30, 0, 0, time.UTC)
		handler := (api{store: testStore{
			reviewQueue: reviewQueueList{
				Total: 1,
				Items: []reviewQueueItem{
					{
						ReportID:         "report-1",
						ACN:              "1000001",
						NarrativeVersion: "v1",
						ProfileID:        "deterministic.v1",
						JobID:            "123e4567-e89b-12d3-a456-426614174000",
						AnalysisVersion:  "223e4567-e89b-12d3-a456-426614174000",
						AnalysisStatus:   "review_required",
						NarrativeExcerpt: "Painel solto.",
						CreatedAt:        now,
						ReviewCount:      0,
					},
				},
			},
		}}).routes()
		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/v1/review-queue?status=all&limit=10", nil))
		if rec.Code != http.StatusOK {
			t.Fatalf("status = %d, want %d", rec.Code, http.StatusOK)
		}
		if !strings.Contains(rec.Body.String(), `"review_reasons":[]`) {
			t.Fatalf("expected empty review_reasons array in body: %s", rec.Body.String())
		}
	})

	t.Run("rejects invalid status, limit, and offset", func(t *testing.T) {
		handler := (api{store: testStore{}}).routes()
		for _, target := range []string{
			"/v1/review-queue?status=closed",
			"/v1/review-queue?limit=0",
			"/v1/review-queue?limit=101",
			"/v1/review-queue?limit=nan",
			"/v1/review-queue?offset=-1",
			"/v1/review-queue?offset=nan",
		} {
			rec := httptest.NewRecorder()
			handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, target, nil))
			if rec.Code != http.StatusBadRequest {
				t.Fatalf("target %s status = %d, want %d", target, rec.Code, http.StatusBadRequest)
			}
		}
	})
}

func TestBuildNarrativeExcerptTrimsAndRespectsRuneBoundary(t *testing.T) {
	short := buildNarrativeExcerpt("  Painel solto.  ", maxExcerptRunes)
	if short != "Painel solto." {
		t.Fatalf("short excerpt = %q, want %q", short, "Painel solto.")
	}

	accented := strings.Repeat("ação ", 80)
	excerpt := buildNarrativeExcerpt(accented, maxExcerptRunes)
	if !utf8.ValidString(excerpt) {
		t.Fatal("excerpt is not valid UTF-8")
	}
	if runeCount := utf8.RuneCountInString(excerpt); runeCount > maxExcerptRunes {
		t.Fatalf("runeCount = %d, want <= %d", runeCount, maxExcerptRunes)
	}
	if strings.HasSuffix(excerpt, " ") {
		t.Fatalf("excerpt has trailing whitespace: %q", excerpt)
	}
}
