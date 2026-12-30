package main

import (
	"net/http"
	"strings"
)

func (a api) getOverview(writer http.ResponseWriter, request *http.Request) {
	days, err := parseOverviewDays(request.URL.Query())
	if err != nil {
		writeError(writer, http.StatusBadRequest, err.Error())
		return
	}
	result, err := a.store.GetOverview(request.Context(), days)
	if err != nil {
		writeError(writer, http.StatusInternalServerError, "overview lookup failed")
		return
	}
	writeJSON(writer, http.StatusOK, normalizeOverviewResponse(result, days))
}

func (a api) getAiOperations(writer http.ResponseWriter, request *http.Request) {
	profileID, err := parseOptionalProfileID(request.URL.Query())
	if err != nil {
		writeError(writer, http.StatusBadRequest, err.Error())
		return
	}
	result, err := a.store.GetAiOperations(request.Context(), profileID)
	if err != nil {
		writeError(writer, http.StatusInternalServerError, "ai operations lookup failed")
		return
	}
	writeJSON(writer, http.StatusOK, normalizeAiOperationsResponse(result, profileID))
}

func normalizeOverviewResponse(response overviewResponse, windowDays int) overviewResponse {
	if response.WindowDays <= 0 {
		response.WindowDays = windowDays
	}
	countsByLabel := make(map[string]taxonomyDistributionItem, len(response.TaxonomyDistribution))
	for _, item := range response.TaxonomyDistribution {
		countsByLabel[item.Label] = item
	}
	normalizedTaxonomy := make([]taxonomyDistributionItem, 0, len(validTaxonomy))
	for _, label := range validTaxonomy {
		existing := countsByLabel[label]
		normalizedTaxonomy = append(normalizedTaxonomy, taxonomyDistributionItem{
			Label:               label,
			EngineCount:         existing.EngineCount,
			HumanCorrectedCount: existing.HumanCorrectedCount,
		})
	}
	response.TaxonomyDistribution = normalizedTaxonomy
	if response.DailySeries == nil {
		response.DailySeries = make([]dailyActivityPoint, 0)
	}
	return response
}

func normalizeAiOperationsResponse(response aiOperationsResponse, profileID string) aiOperationsResponse {
	trimmedProfile := strings.TrimSpace(profileID)
	if trimmedProfile == "" {
		response.ProfileID = nil
	} else {
		p := trimmedProfile
		response.ProfileID = &p
	}
	if response.AvailableProfiles == nil {
		response.AvailableProfiles = make([]string, 0)
	}
	if response.Budgets == nil {
		response.Budgets = make([]profileBudgetSummary, 0)
	}
	if response.JobReliability.TopErrors == nil {
		response.JobReliability.TopErrors = make([]jobErrorCount, 0)
	}
	if response.EngineVersions == nil {
		response.EngineVersions = make([]engineVersionUsage, 0)
	}
	if response.InferenceSummary.Currency == nil && len(response.Budgets) > 0 {
		response.InferenceSummary.Currency = resolveSingleCurrency(response.Budgets)
	}
	response.InferenceSummary.CostPerCompletedAnalysis = computeCostPerCompletedAnalysis(
		response.InferenceSummary.TotalSpent,
		response.InferenceSummary.CompletedAnalyses,
	)
	if response.InferenceSummary.Currency == nil {
		response.InferenceSummary.CostPerCompletedAnalysis = nil
	}
	response.JobReliability.RetryRate = computeRetryRate(
		response.JobReliability.RetriedJobs,
		response.JobReliability.TotalJobs,
	)
	return response
}

func computeCostPerCompletedAnalysis(totalSpent float64, completedAnalyses int) *float64 {
	if completedAnalyses <= 0 {
		return nil
	}
	cost := totalSpent / float64(completedAnalyses)
	return &cost
}

func computeRetryRate(retriedJobs int, totalJobs int) float64 {
	if totalJobs <= 0 {
		return 0
	}
	return float64(retriedJobs) / float64(totalJobs)
}

func resolveSingleCurrency(budgets []profileBudgetSummary) *string {
	if len(budgets) == 0 {
		return nil
	}
	first := strings.TrimSpace(budgets[0].Currency)
	if first == "" {
		return nil
	}
	for _, budget := range budgets[1:] {
		if strings.TrimSpace(budget.Currency) != first {
			return nil
		}
	}
	return &first
}
