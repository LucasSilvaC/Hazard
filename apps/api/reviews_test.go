package main

import (
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func TestCreateReviewValidatesDecisionsAndTaxonomy(t *testing.T) {
	label := "Human Factors"
	invalidLabel := "Unknown Taxonomy"
	emptyLabel := ""

	for _, scenario := range []struct {
		name    string
		request createHumanReviewRequest
		wantErr bool
	}{
		{
			name: "approved without label",
			request: createHumanReviewRequest{
				Decision:      "approved",
				Justification: "Evidence supports classification.",
				ReviewerID:    "analyst-1",
			},
			wantErr: false,
		},
		{
			name: "rejected without label",
			request: createHumanReviewRequest{
				Decision:      "rejected",
				Justification: "Quote is unrelated to outcome.",
				ReviewerID:    "analyst-2",
			},
			wantErr: false,
		},
		{
			name: "corrected with valid taxonomy label",
			request: createHumanReviewRequest{
				Decision:       "corrected",
				CorrectedLabel: &label,
				Justification:  "Primary driver was crew fatigue.",
				ReviewerID:     "analyst-3",
			},
			wantErr: false,
		},
		{
			name: "corrected without label",
			request: createHumanReviewRequest{
				Decision:      "corrected",
				Justification: "Needs reclassification.",
				ReviewerID:    "analyst-1",
			},
			wantErr: true,
		},
		{
			name: "corrected with invalid taxonomy label",
			request: createHumanReviewRequest{
				Decision:       "corrected",
				CorrectedLabel: &invalidLabel,
				Justification:  "Needs reclassification.",
				ReviewerID:     "analyst-1",
			},
			wantErr: true,
		},
		{
			name: "approved with corrected label rejected",
			request: createHumanReviewRequest{
				Decision:       "approved",
				CorrectedLabel: &label,
				Justification:  "Valid.",
				ReviewerID:     "analyst-1",
			},
			wantErr: true,
		},
		{
			name: "rejected with empty corrected label rejected",
			request: createHumanReviewRequest{
				Decision:       "rejected",
				CorrectedLabel: &emptyLabel,
				Justification:  "Valid.",
				ReviewerID:     "analyst-1",
			},
			wantErr: true,
		},
		{
			name: "unknown decision",
			request: createHumanReviewRequest{
				Decision:      "deferred",
				Justification: "Wait.",
				ReviewerID:    "analyst-1",
			},
			wantErr: true,
		},
		{
			name: "blank justification",
			request: createHumanReviewRequest{
				Decision:      "approved",
				Justification: "   ",
				ReviewerID:    "analyst-1",
			},
			wantErr: true,
		},
		{
			name: "nul in reviewer_id",
			request: createHumanReviewRequest{
				Decision:      "approved",
				Justification: "Checked.",
				ReviewerID:    "analyst\x001",
			},
			wantErr: true,
		},
	} {
		t.Run(scenario.name, func(t *testing.T) {
			err := validateCreateReview(scenario.request)
			if (err != nil) != scenario.wantErr {
				t.Fatalf("validateCreateReview() error = %v, wantErr = %v", err, scenario.wantErr)
			}
		})
	}
}

func TestCreateReviewAcceptsAllTaxonomyLabels(t *testing.T) {
	for _, label := range []string{
		"Human Factors",
		"Aircraft",
		"Procedure",
		"Company Policy",
		"Documentation",
		"Parts and Tools",
		"Other Operations",
	} {
		copied := label
		request := createHumanReviewRequest{
			Decision:       "corrected",
			CorrectedLabel: &copied,
			Justification:  "Verified against narrative.",
			ReviewerID:     "reviewer-1",
		}
		if err := validateCreateReview(request); err != nil {
			t.Fatalf("validateCreateReview() rejected valid label %q: %v", label, err)
		}
	}
}

func TestCreateReviewEndpointCreatedAndStrictJSON(t *testing.T) {
	t.Run("creates corrected review and normalizes uuid", func(t *testing.T) {
		var seenReportID string
		var seenVersion string
		var seenReq createHumanReviewRequest
		handler := (api{store: testStore{
			seenCreateReportID:    &seenReportID,
			seenCreateAnalysisVer: &seenVersion,
			seenCreateRequest:     &seenReq,
		}}).routes()

		body := `{"decision":"corrected","corrected_label":"Procedure","justification":"Checklist step skipped.","reviewer_id":"ana.silva"}`
		req := httptest.NewRequest(http.MethodPost, "/v1/reports/report-42/analyses/123E4567-E89B-12D3-A456-426614174000/reviews", strings.NewReader(body))
		req.Header.Set("Content-Type", "application/json")
		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, req)

		if rec.Code != http.StatusCreated {
			t.Fatalf("status = %d, want %d: %s", rec.Code, http.StatusCreated, rec.Body.String())
		}
		if seenReportID != "report-42" || seenVersion != "123e4567-e89b-12d3-a456-426614174000" {
			t.Fatalf("seen = (%q, %q)", seenReportID, seenVersion)
		}
		if seenReq.CorrectedLabel == nil || *seenReq.CorrectedLabel != "Procedure" {
			t.Fatalf("corrected_label = %v, want Procedure", seenReq.CorrectedLabel)
		}
		var decoded map[string]any
		if err := json.Unmarshal(rec.Body.Bytes(), &decoded); err != nil {
			t.Fatalf("invalid json response: %v", err)
		}
		for _, key := range []string{"review_id", "report_id", "analysis_version", "decision", "corrected_label", "justification", "reviewer_id", "created_at"} {
			if _, ok := decoded[key]; !ok {
				t.Fatalf("missing key %q in response: %s", key, rec.Body.String())
			}
		}
	})

	t.Run("accepts approved review with explicit null corrected_label", func(t *testing.T) {
		handler := (api{store: testStore{}}).routes()
		body := `{"decision":"approved","corrected_label":null,"justification":"Confirmed.","reviewer_id":"ana.silva"}`
		req := httptest.NewRequest(http.MethodPost, "/v1/reports/report-42/analyses/123e4567-e89b-12d3-a456-426614174000/reviews", strings.NewReader(body))
		req.Header.Set("Content-Type", "application/json")
		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, req)
		if rec.Code != http.StatusCreated {
			t.Fatalf("status = %d, want %d: %s", rec.Code, http.StatusCreated, rec.Body.String())
		}
	})

	t.Run("rejects unknown and case-aliased fields", func(t *testing.T) {
		handler := (api{store: testStore{}}).routes()
		for _, payload := range []string{
			`{"decision":"approved","justification":"ok","reviewer_id":"r1","extra":1}`,
			`{"Decision":"approved","justification":"ok","reviewer_id":"r1"}`,
		} {
			req := httptest.NewRequest(http.MethodPost, "/v1/reports/report-42/analyses/123e4567-e89b-12d3-a456-426614174000/reviews", strings.NewReader(payload))
			req.Header.Set("Content-Type", "application/json")
			rec := httptest.NewRecorder()
			handler.ServeHTTP(rec, req)
			if rec.Code != http.StatusBadRequest {
				t.Fatalf("payload %s status = %d, want %d", payload, rec.Code, http.StatusBadRequest)
			}
		}
	})

	t.Run("maps invalid path, media type, not found, and internal errors", func(t *testing.T) {
		validBody := `{"decision":"approved","justification":"Confirmed.","reviewer_id":"ana"}`

		badUUIDReq := httptest.NewRequest(http.MethodPost, "/v1/reports/report-42/analyses/not-a-uuid/reviews", strings.NewReader(validBody))
		badUUIDReq.Header.Set("Content-Type", "application/json")
		badUUIDRec := httptest.NewRecorder()
		(api{store: testStore{}}).routes().ServeHTTP(badUUIDRec, badUUIDReq)
		if badUUIDRec.Code != http.StatusBadRequest {
			t.Fatalf("bad uuid status = %d, want %d", badUUIDRec.Code, http.StatusBadRequest)
		}

		badMediaReq := httptest.NewRequest(http.MethodPost, "/v1/reports/report-42/analyses/123e4567-e89b-12d3-a456-426614174000/reviews", strings.NewReader(validBody))
		badMediaReq.Header.Set("Content-Type", "text/plain")
		badMediaRec := httptest.NewRecorder()
		(api{store: testStore{}}).routes().ServeHTTP(badMediaRec, badMediaReq)
		if badMediaRec.Code != http.StatusUnsupportedMediaType {
			t.Fatalf("bad media status = %d, want %d", badMediaRec.Code, http.StatusUnsupportedMediaType)
		}

		notFoundReq := httptest.NewRequest(http.MethodPost, "/v1/reports/report-42/analyses/123e4567-e89b-12d3-a456-426614174000/reviews", strings.NewReader(validBody))
		notFoundReq.Header.Set("Content-Type", "application/json")
		notFoundRec := httptest.NewRecorder()
		(api{store: testStore{createReviewError: ErrNotFound}}).routes().ServeHTTP(notFoundRec, notFoundReq)
		if notFoundRec.Code != http.StatusNotFound {
			t.Fatalf("not found status = %d, want %d", notFoundRec.Code, http.StatusNotFound)
		}

		internalReq := httptest.NewRequest(http.MethodPost, "/v1/reports/report-42/analyses/123e4567-e89b-12d3-a456-426614174000/reviews", strings.NewReader(validBody))
		internalReq.Header.Set("Content-Type", "application/json")
		internalRec := httptest.NewRecorder()
		(api{store: testStore{createReviewError: errors.New("db down")}}).routes().ServeHTTP(internalRec, internalReq)
		if internalRec.Code != http.StatusInternalServerError {
			t.Fatalf("internal status = %d, want %d", internalRec.Code, http.StatusInternalServerError)
		}
	})
}

func TestListReviewsEndpointReturnsEmptyArrayAndMapsErrors(t *testing.T) {
	t.Run("returns empty array rather than null", func(t *testing.T) {
		var seenReport string
		var seenVersion string
		handler := (api{store: testStore{
			seenListReportID:    &seenReport,
			seenListAnalysisVer: &seenVersion,
		}}).routes()

		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/v1/reports/report-1/analyses/123E4567-E89B-12D3-A456-426614174000/reviews", nil))
		if rec.Code != http.StatusOK {
			t.Fatalf("status = %d, want %d", rec.Code, http.StatusOK)
		}
		if seenReport != "report-1" || seenVersion != "123e4567-e89b-12d3-a456-426614174000" {
			t.Fatalf("seen = (%q, %q)", seenReport, seenVersion)
		}
		if strings.TrimSpace(rec.Body.String()) != `{"items":[]}` {
			t.Fatalf("body = %s, want {\"items\":[]}", rec.Body.String())
		}
	})

	t.Run("returns populated review list", func(t *testing.T) {
		now := time.Date(2026, 12, 29, 10, 0, 0, 0, time.UTC)
		label := "Aircraft"
		handler := (api{store: testStore{
			reviews: []humanReview{
				{
					ReviewID:        "323e4567-e89b-12d3-a456-426614174000",
					ReportID:        "report-1",
					AnalysisVersion: "123e4567-e89b-12d3-a456-426614174000",
					Decision:        "corrected",
					CorrectedLabel:  &label,
					Justification:   "Mechanical component failure.",
					ReviewerID:      "reviewer-1",
					CreatedAt:       now,
				},
			},
		}}).routes()

		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/v1/reports/report-1/analyses/123e4567-e89b-12d3-a456-426614174000/reviews", nil))
		if rec.Code != http.StatusOK {
			t.Fatalf("status = %d, want %d", rec.Code, http.StatusOK)
		}
		var body humanReviewList
		if err := json.Unmarshal(rec.Body.Bytes(), &body); err != nil {
			t.Fatalf("unmarshal failed: %v", err)
		}
		if len(body.Items) != 1 || body.Items[0].CorrectedLabel == nil || *body.Items[0].CorrectedLabel != "Aircraft" {
			t.Fatalf("unexpected items: %+v", body.Items)
		}
	})

	t.Run("maps invalid uuid and not found", func(t *testing.T) {
		badRec := httptest.NewRecorder()
		(api{store: testStore{}}).routes().ServeHTTP(badRec, httptest.NewRequest(http.MethodGet, "/v1/reports/report-1/analyses/bad/reviews", nil))
		if badRec.Code != http.StatusBadRequest {
			t.Fatalf("bad uuid status = %d, want %d", badRec.Code, http.StatusBadRequest)
		}

		notFoundRec := httptest.NewRecorder()
		(api{store: testStore{listReviewsError: ErrNotFound}}).routes().ServeHTTP(notFoundRec, httptest.NewRequest(http.MethodGet, "/v1/reports/report-1/analyses/123e4567-e89b-12d3-a456-426614174000/reviews", nil))
		if notFoundRec.Code != http.StatusNotFound {
			t.Fatalf("not found status = %d, want %d", notFoundRec.Code, http.StatusNotFound)
		}
	})
}
