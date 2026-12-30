package main

import (
	"errors"
	"net/http"
)

func (a api) createReview(writer http.ResponseWriter, request *http.Request) {
	reportID := request.PathValue("report_id")
	analysisVersion, ok := parseUUID(request.PathValue("analysis_version"))
	if !validText(reportID) || !ok {
		writeError(writer, http.StatusBadRequest, "report_id and analysis_version must be valid")
		return
	}
	var input createHumanReviewRequest
	if status, err := decodeJSONBody(request, &input); err != nil {
		writeError(writer, status, err.Error())
		return
	}
	if err := validateCreateReview(input); err != nil {
		writeError(writer, http.StatusBadRequest, err.Error())
		return
	}
	result, err := a.store.CreateReview(request.Context(), reportID, analysisVersion, input)
	if errors.Is(err, ErrNotFound) {
		writeError(writer, http.StatusNotFound, "analysis version not found for report")
		return
	}
	if err != nil {
		writeError(writer, http.StatusInternalServerError, "review creation failed")
		return
	}
	writeJSON(writer, http.StatusCreated, result)
}

func (a api) listReviews(writer http.ResponseWriter, request *http.Request) {
	reportID := request.PathValue("report_id")
	analysisVersion, ok := parseUUID(request.PathValue("analysis_version"))
	if !validText(reportID) || !ok {
		writeError(writer, http.StatusBadRequest, "report_id and analysis_version must be valid")
		return
	}
	items, err := a.store.ListReviews(request.Context(), reportID, analysisVersion)
	if errors.Is(err, ErrNotFound) {
		writeError(writer, http.StatusNotFound, "analysis version not found for report")
		return
	}
	if err != nil {
		writeError(writer, http.StatusInternalServerError, "review lookup failed")
		return
	}
	if items == nil {
		items = make([]humanReview, 0)
	}
	writeJSON(writer, http.StatusOK, humanReviewList{Items: items})
}
