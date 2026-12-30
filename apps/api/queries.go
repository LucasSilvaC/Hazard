package main

import (
	"errors"
	"net/http"
)

func (a api) listAnalysisProfiles(writer http.ResponseWriter, request *http.Request) {
	items, err := a.store.ListAnalysisProfiles(request.Context())
	if err != nil {
		writeError(writer, http.StatusInternalServerError, "analysis profile lookup failed")
		return
	}
	if items == nil {
		items = make([]analysisProfile, 0)
	}
	writeJSON(writer, http.StatusOK, analysisProfileList{Items: items})
}

func (a api) listIncidents(writer http.ResponseWriter, request *http.Request) {
	filter, err := parseIncidentFilter(request.URL.Query())
	if err != nil {
		writeError(writer, http.StatusBadRequest, err.Error())
		return
	}
	result, err := a.store.ListIncidents(request.Context(), filter)
	if err != nil {
		writeError(writer, http.StatusInternalServerError, "incident lookup failed")
		return
	}
	if result.Items == nil {
		result.Items = make([]incidentSummary, 0)
	}
	writeJSON(writer, http.StatusOK, result)
}

func (a api) getIncident(writer http.ResponseWriter, request *http.Request) {
	reportID := request.PathValue("report_id")
	if !validText(reportID) {
		writeError(writer, http.StatusBadRequest, "report_id is required")
		return
	}
	result, err := a.store.GetIncident(request.Context(), reportID)
	if errors.Is(err, ErrNotFound) {
		writeError(writer, http.StatusNotFound, "incident not found")
		return
	}
	if err != nil {
		writeError(writer, http.StatusInternalServerError, "incident lookup failed")
		return
	}
	writeJSON(writer, http.StatusOK, normalizeIncidentDetail(result))
}

func (a api) listReviewQueue(writer http.ResponseWriter, request *http.Request) {
	filter, err := parseReviewQueueFilter(request.URL.Query())
	if err != nil {
		writeError(writer, http.StatusBadRequest, err.Error())
		return
	}
	result, err := a.store.ListReviewQueue(request.Context(), filter)
	if err != nil {
		writeError(writer, http.StatusInternalServerError, "review queue lookup failed")
		return
	}
	writeJSON(writer, http.StatusOK, normalizeReviewQueueList(result))
}

func normalizeIncidentDetail(detail incidentDetail) incidentDetail {
	if detail.Narratives == nil {
		detail.Narratives = make([]narrativeDetail, 0)
	}
	if detail.Jobs == nil {
		detail.Jobs = make([]job, 0)
	}
	if detail.Analyses == nil {
		detail.Analyses = make([]publishedAnalysisDetail, 0)
	}
	for index := range detail.Analyses {
		if detail.Analyses[index].Reviews == nil {
			detail.Analyses[index].Reviews = make([]humanReview, 0)
		}
	}
	return detail
}

func normalizeReviewQueueList(list reviewQueueList) reviewQueueList {
	if list.Items == nil {
		list.Items = make([]reviewQueueItem, 0)
	}
	for index := range list.Items {
		if list.Items[index].ReviewReasons == nil {
			list.Items[index].ReviewReasons = make([]string, 0)
		}
	}
	return list
}
