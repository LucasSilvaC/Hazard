package main

import (
	"encoding/json"
	"errors"
	"math"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func TestGetOverviewEndpointDefaultsAndExplicitDays(t *testing.T) {
	for _, scenario := range []struct {
		name     string
		target   string
		wantDays int
	}{
		{"default", "/v1/overview", 30},
		{"7 days", "/v1/overview?days=7", 7},
		{"90 days", "/v1/overview?days=90", 90},
		{"365 days", "/v1/overview?days=365", 365},
	} {
		t.Run(scenario.name, func(t *testing.T) {
			var seenDays int
			handler := (api{store: testStore{seenOverviewDays: &seenDays}}).routes()
			rec := httptest.NewRecorder()
			handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, scenario.target, nil))
			if rec.Code != http.StatusOK {
				t.Fatalf("status = %d, want %d: %s", rec.Code, http.StatusOK, rec.Body.String())
			}
			if seenDays != scenario.wantDays {
				t.Fatalf("seenDays = %d, want %d", seenDays, scenario.wantDays)
			}
			var decoded overviewResponse
			if err := json.Unmarshal(rec.Body.Bytes(), &decoded); err != nil {
				t.Fatalf("unmarshal failed: %v", err)
			}
			if decoded.WindowDays != scenario.wantDays {
				t.Fatalf("window_days = %d, want %d", decoded.WindowDays, scenario.wantDays)
			}
		})
	}
}

func TestGetOverviewEndpointRejectsInvalidDays(t *testing.T) {
	handler := (api{store: testStore{}}).routes()
	for _, target := range []string{
		"/v1/overview?days=0",
		"/v1/overview?days=-1",
		"/v1/overview?days=366",
		"/v1/overview?days=abc",
		"/v1/overview?days=7.5",
	} {
		t.Run(target, func(t *testing.T) {
			rec := httptest.NewRecorder()
			handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, target, nil))
			if rec.Code != http.StatusBadRequest {
				t.Fatalf("target %s status = %d, want %d", target, rec.Code, http.StatusBadRequest)
			}
		})
	}
}

func TestGetOverviewEndpointNormalizesEmptyStoreAndMapsErrors(t *testing.T) {
	t.Run("empty store returns 7 canonical labels and empty daily_series array", func(t *testing.T) {
		handler := (api{store: testStore{}}).routes()
		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/v1/overview", nil))
		if rec.Code != http.StatusOK {
			t.Fatalf("status = %d, want %d", rec.Code, http.StatusOK)
		}
		body := rec.Body.String()
		if !strings.Contains(body, `"daily_series":[]`) {
			t.Fatalf("expected empty daily_series array in body: %s", body)
		}
		var decoded overviewResponse
		if err := json.Unmarshal(rec.Body.Bytes(), &decoded); err != nil {
			t.Fatalf("unmarshal failed: %v", err)
		}
		if len(decoded.TaxonomyDistribution) != len(validTaxonomy) {
			t.Fatalf("taxonomy len = %d, want %d", len(decoded.TaxonomyDistribution), len(validTaxonomy))
		}
		for index, label := range validTaxonomy {
			if decoded.TaxonomyDistribution[index].Label != label {
				t.Fatalf("taxonomy[%d].label = %q, want %q", index, decoded.TaxonomyDistribution[index].Label, label)
			}
		}
	})

	t.Run("maps store error to 500", func(t *testing.T) {
		handler := (api{store: testStore{overviewError: errors.New("boom")}}).routes()
		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/v1/overview", nil))
		if rec.Code != http.StatusInternalServerError {
			t.Fatalf("status = %d, want %d", rec.Code, http.StatusInternalServerError)
		}
	})
}

func TestGetOverviewEndpointSerializesFullPayload(t *testing.T) {
	handler := (api{store: testStore{
		overview: overviewResponse{
			WindowDays: 7,
			Totals: overviewTotals{
				TotalReports:           12,
				TotalNarratives:        14,
				TotalAnalyses:          10,
				CompletedAnalyses:      7,
				ReviewRequiredAnalyses: 3,
				PendingReviewCount:     4,
				ReviewedAnalysesCount:  6,
				ActiveJobsCount:        2,
				FailedJobsCount:        1,
			},
			TaxonomyDistribution: []taxonomyDistributionItem{
				{Label: "Procedure", EngineCount: 4, HumanCorrectedCount: 1},
				{Label: "Human Factors", EngineCount: 3, HumanCorrectedCount: 2},
			},
			ReviewDecisions: reviewDecisionTotals{
				Approved:  4,
				Corrected: 3,
				Rejected:  1,
			},
			DailySeries: []dailyActivityPoint{
				{
					Date:                   "2026-12-29",
					JobsCreated:            3,
					CompletedAnalyses:      2,
					ReviewRequiredAnalyses: 1,
					HumanReviews:           2,
				},
			},
		},
	}}).routes()

	rec := httptest.NewRecorder()
	handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/v1/overview?days=7", nil))
	if rec.Code != http.StatusOK {
		t.Fatalf("status = %d, want %d", rec.Code, http.StatusOK)
	}
	var decoded overviewResponse
	if err := json.Unmarshal(rec.Body.Bytes(), &decoded); err != nil {
		t.Fatalf("unmarshal failed: %v", err)
	}
	if decoded.Totals.TotalReports != 12 || decoded.ReviewDecisions.Corrected != 3 || len(decoded.DailySeries) != 1 {
		t.Fatalf("unexpected decoded overview: %+v", decoded)
	}
	if decoded.TaxonomyDistribution[0].Label != "Human Factors" || decoded.TaxonomyDistribution[0].EngineCount != 3 || decoded.TaxonomyDistribution[0].HumanCorrectedCount != 2 {
		t.Fatalf("unexpected taxonomy[0]: %+v", decoded.TaxonomyDistribution[0])
	}
	if decoded.TaxonomyDistribution[2].Label != "Procedure" || decoded.TaxonomyDistribution[2].EngineCount != 4 || decoded.TaxonomyDistribution[2].HumanCorrectedCount != 1 {
		t.Fatalf("unexpected taxonomy[2]: %+v", decoded.TaxonomyDistribution[2])
	}
}

func TestGetAiOperationsEndpointFilteringValidationAndNormalization(t *testing.T) {
	t.Run("unfiltered empty store returns null profile_id, empty arrays, and null cost", func(t *testing.T) {
		var seenProfile string
		handler := (api{store: testStore{seenAiProfileID: &seenProfile}}).routes()
		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/v1/ai-operations", nil))
		if rec.Code != http.StatusOK {
			t.Fatalf("status = %d, want %d", rec.Code, http.StatusOK)
		}
		if seenProfile != "" {
			t.Fatalf("seenProfile = %q, want empty", seenProfile)
		}
		body := rec.Body.String()
		for _, expected := range []string{
			`"profile_id":null`,
			`"available_profiles":[]`,
			`"budgets":[]`,
			`"top_errors":[]`,
			`"engine_versions":[]`,
			`"cost_per_completed_analysis":null`,
		} {
			if !strings.Contains(body, expected) {
				t.Fatalf("expected %s in body: %s", expected, body)
			}
		}
	})

	t.Run("filtered profile_id and non-zero cost_per_completed_analysis", func(t *testing.T) {
		var seenProfile string
		now := time.Date(2026, 12, 29, 14, 0, 0, 0, time.UTC)
		handler := (api{store: testStore{
			seenAiProfileID: &seenProfile,
			aiOperations: aiOperationsResponse{
				AvailableProfiles: []string{"deterministic.v1"},
				Budgets: []profileBudgetSummary{
					{
						ProfileID:       "deterministic.v1",
						Currency:        "USD",
						BudgetLimit:     1.0,
						PerCallCap:      0.01,
						Spent:           0.50,
						Held:            0.10,
						Remaining:       0.40,
						Overrun:         false,
						RateCardVersion: "synthetic.v1",
						UpdatedAt:       now,
					},
				},
				InferenceSummary: inferenceOperationsSummary{
					SettledCalls:      5,
					InFlightCalls:     1,
					UnknownCalls:      0,
					TotalCalls:        6,
					TotalSpent:        0.50,
					TotalHeld:         0.10,
					CacheEntries:      3,
					CompletedAnalyses: 2,
				},
				JobReliability: jobReliabilitySummary{
					TotalJobs:     4,
					TotalAttempts: 5,
					RetriedJobs:   1,
					States:        jobStateCounts{Succeeded: 3, Failed: 1},
					Outcomes:      jobOutcomeCounts{Completed: 2, ReviewRequired: 1, LeaseExpired: 1, TerminalError: 1},
					TopErrors:     []jobErrorCount{{ErrorCode: "lease_expired", Count: 1}},
				},
				EngineVersions: []engineVersionUsage{
					{
						ProfileID:           "deterministic.v1",
						GraphVersion:        "graph.v1",
						PromptVersion:       "prompt.v1",
						CompletedCount:      2,
						ReviewRequiredCount: 1,
						TotalCount:          3,
					},
				},
			},
		}}).routes()

		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/v1/ai-operations?profile_id=%20deterministic.v1%20", nil))
		if rec.Code != http.StatusOK {
			t.Fatalf("status = %d, want %d", rec.Code, http.StatusOK)
		}
		if seenProfile != "deterministic.v1" {
			t.Fatalf("seenProfile = %q, want deterministic.v1", seenProfile)
		}
		var decoded aiOperationsResponse
		if err := json.Unmarshal(rec.Body.Bytes(), &decoded); err != nil {
			t.Fatalf("unmarshal failed: %v", err)
		}
		if decoded.ProfileID == nil || *decoded.ProfileID != "deterministic.v1" {
			t.Fatalf("profile_id = %v, want deterministic.v1", decoded.ProfileID)
		}
		if decoded.InferenceSummary.Currency == nil || *decoded.InferenceSummary.Currency != "USD" {
			t.Fatalf("currency = %v, want USD", decoded.InferenceSummary.Currency)
		}
		if decoded.InferenceSummary.CostPerCompletedAnalysis == nil || math.Abs(*decoded.InferenceSummary.CostPerCompletedAnalysis-0.25) > 1e-9 {
			t.Fatalf("cost_per_completed_analysis = %v, want 0.25", decoded.InferenceSummary.CostPerCompletedAnalysis)
		}
		if math.Abs(decoded.JobReliability.RetryRate-0.25) > 1e-9 {
			t.Fatalf("retry_rate = %v, want 0.25", decoded.JobReliability.RetryRate)
		}
	})

	t.Run("rejects NUL byte or invalid utf8 in profile_id with 400", func(t *testing.T) {
		handler := (api{store: testStore{}}).routes()
		for _, target := range []string{
			"/v1/ai-operations?profile_id=bad%00id",
			"/v1/ai-operations?profile_id=%ff",
		} {
			rec := httptest.NewRecorder()
			handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, target, nil))
			if rec.Code != http.StatusBadRequest {
				t.Fatalf("target %s status = %d, want %d", target, rec.Code, http.StatusBadRequest)
			}
		}
	})

	t.Run("maps store error to 500", func(t *testing.T) {
		handler := (api{store: testStore{aiOperationsError: errors.New("boom")}}).routes()
		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/v1/ai-operations", nil))
		if rec.Code != http.StatusInternalServerError {
			t.Fatalf("status = %d, want %d", rec.Code, http.StatusInternalServerError)
		}
	})
}

func TestOperationsNormalizationAndMetricHelpers(t *testing.T) {
	t.Run("computeCostPerCompletedAnalysis", func(t *testing.T) {
		if got := computeCostPerCompletedAnalysis(1.25, 0); got != nil {
			t.Fatalf("cost with 0 completed = %v, want nil", *got)
		}
		if got := computeCostPerCompletedAnalysis(1.25, -2); got != nil {
			t.Fatalf("cost with negative completed = %v, want nil", *got)
		}
		got := computeCostPerCompletedAnalysis(1.50, 3)
		if got == nil || math.Abs(*got-0.50) > 1e-9 {
			t.Fatalf("cost = %v, want 0.50", got)
		}
	})

	t.Run("computeRetryRate", func(t *testing.T) {
		if got := computeRetryRate(0, 0); got != 0 {
			t.Fatalf("retry rate with 0 jobs = %v, want 0", got)
		}
		if got := computeRetryRate(2, 8); math.Abs(got-0.25) > 1e-9 {
			t.Fatalf("retry rate = %v, want 0.25", got)
		}
	})

	t.Run("resolveSingleCurrency", func(t *testing.T) {
		if got := resolveSingleCurrency(nil); got != nil {
			t.Fatalf("empty budgets currency = %v, want nil", *got)
		}
		single := resolveSingleCurrency([]profileBudgetSummary{
			{Currency: "USD"},
			{Currency: "USD"},
		})
		if single == nil || *single != "USD" {
			t.Fatalf("single currency = %v, want USD", single)
		}
		mixed := resolveSingleCurrency([]profileBudgetSummary{
			{Currency: "USD"},
			{Currency: "EUR"},
		})
		if mixed != nil {
			t.Fatalf("mixed currency = %v, want nil", *mixed)
		}
	})

	t.Run("normalizeOverviewResponse preserves counts in canonical taxonomy order", func(t *testing.T) {
		normalized := normalizeOverviewResponse(overviewResponse{
			TaxonomyDistribution: []taxonomyDistributionItem{
				{Label: "Other Operations", EngineCount: 5, HumanCorrectedCount: 2},
			},
		}, 14)
		if normalized.WindowDays != 14 {
			t.Fatalf("window_days = %d, want 14", normalized.WindowDays)
		}
		if len(normalized.TaxonomyDistribution) != 7 {
			t.Fatalf("taxonomy len = %d, want 7", len(normalized.TaxonomyDistribution))
		}
		last := normalized.TaxonomyDistribution[6]
		if last.Label != "Other Operations" || last.EngineCount != 5 || last.HumanCorrectedCount != 2 {
			t.Fatalf("last taxonomy = %+v, want Other Operations (5, 2)", last)
		}
		if normalized.DailySeries == nil {
			t.Fatal("daily_series must not be nil")
		}
	})

	t.Run("normalizeAiOperationsResponse guarantees non-nil slices and derived metrics", func(t *testing.T) {
		normalized := normalizeAiOperationsResponse(aiOperationsResponse{
			InferenceSummary: inferenceOperationsSummary{
				TotalSpent:        0.90,
				CompletedAnalyses: 3,
			},
			Budgets: []profileBudgetSummary{{Currency: "USD"}},
			JobReliability: jobReliabilitySummary{
				TotalJobs:   5,
				RetriedJobs: 2,
			},
		}, "deterministic.v1")
		if normalized.ProfileID == nil || *normalized.ProfileID != "deterministic.v1" {
			t.Fatalf("profile_id = %v, want deterministic.v1", normalized.ProfileID)
		}
		if normalized.AvailableProfiles == nil || normalized.Budgets == nil || normalized.JobReliability.TopErrors == nil || normalized.EngineVersions == nil {
			t.Fatal("all slices must be non-nil")
		}
		if normalized.InferenceSummary.CostPerCompletedAnalysis == nil || math.Abs(*normalized.InferenceSummary.CostPerCompletedAnalysis-0.30) > 1e-9 {
			t.Fatalf("cost_per_completed_analysis = %v, want 0.30", normalized.InferenceSummary.CostPerCompletedAnalysis)
		}
		if math.Abs(normalized.JobReliability.RetryRate-0.40) > 1e-9 {
			t.Fatalf("retry_rate = %v, want 0.40", normalized.JobReliability.RetryRate)
		}
	})

	t.Run("mixed currencies do not produce a cost per completed analysis", func(t *testing.T) {
		normalized := normalizeAiOperationsResponse(aiOperationsResponse{
			Budgets: []profileBudgetSummary{{Currency: "USD"}, {Currency: "BRL"}},
			InferenceSummary: inferenceOperationsSummary{
				TotalSpent:        3,
				CompletedAnalyses: 2,
			},
		}, "")
		if normalized.InferenceSummary.Currency != nil || normalized.InferenceSummary.CostPerCompletedAnalysis != nil {
			t.Fatal("mixed currencies must leave aggregate currency and unit cost unavailable")
		}
	})
}
