package main

import (
	"errors"
	"net/http"
)

type api struct {
	store store
}

func (a api) routes() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /healthz", a.health)
	mux.HandleFunc("POST /v1/imports/asrs", a.importASRS)
	mux.HandleFunc("POST /v1/reports/{report_id}/analysis-jobs", a.scheduleAnalysis)
	mux.HandleFunc("GET /v1/analysis-jobs/{job_id}", a.getJob)
	mux.HandleFunc("GET /v1/reports/{report_id}/analyses/{analysis_version}", a.getAnalysis)
	mux.HandleFunc("GET /v1/analysis-profiles", a.listAnalysisProfiles)
	mux.HandleFunc("GET /v1/incidents", a.listIncidents)
	mux.HandleFunc("GET /v1/incidents/{report_id}", a.getIncident)
	mux.HandleFunc("GET /v1/review-queue", a.listReviewQueue)
	mux.HandleFunc("POST /v1/reports/{report_id}/analyses/{analysis_version}/reviews", a.createReview)
	mux.HandleFunc("GET /v1/reports/{report_id}/analyses/{analysis_version}/reviews", a.listReviews)
	mux.HandleFunc("GET /v1/overview", a.getOverview)
	mux.HandleFunc("GET /v1/ai-operations", a.getAiOperations)
	return mux
}

func (a api) health(writer http.ResponseWriter, request *http.Request) {
	if err := a.store.Ping(request.Context()); err != nil {
		writeError(writer, http.StatusServiceUnavailable, "database unavailable")
		return
	}
	writeJSON(writer, http.StatusOK, map[string]string{"status": "ok"})
}

func (a api) importASRS(writer http.ResponseWriter, request *http.Request) {
	var input importRequest
	if status, err := decodeJSONBody(request, &input); err != nil {
		writeError(writer, status, err.Error())
		return
	}
	if err := validateImport(input); err != nil {
		writeError(writer, http.StatusBadRequest, err.Error())
		return
	}
	result, created, err := a.store.Import(request.Context(), input)
	if errors.Is(err, ErrConflict) {
		writeError(writer, http.StatusConflict, "report or narrative version conflicts with existing data")
		return
	}
	if err != nil {
		writeError(writer, http.StatusInternalServerError, "import failed")
		return
	}
	writeJSON(writer, createdStatus(created, http.StatusCreated), result)
}

func (a api) scheduleAnalysis(writer http.ResponseWriter, request *http.Request) {
	reportID := request.PathValue("report_id")
	if !validText(reportID) {
		writeError(writer, http.StatusBadRequest, "report_id is required")
		return
	}
	var input scheduleRequest
	if status, err := decodeJSONBody(request, &input); err != nil {
		writeError(writer, status, err.Error())
		return
	}
	if err := validateSchedule(reportID, input); err != nil {
		writeError(writer, http.StatusBadRequest, err.Error())
		return
	}
	result, created, err := a.store.Schedule(request.Context(), reportID, input)
	if errors.Is(err, ErrNotFound) {
		writeError(writer, http.StatusNotFound, "report, narrative version, or profile not found")
		return
	}
	if err != nil {
		writeError(writer, http.StatusInternalServerError, "job scheduling failed")
		return
	}
	writeJSON(writer, createdStatus(created, http.StatusAccepted), result)
}

func (a api) getJob(writer http.ResponseWriter, request *http.Request) {
	jobID, ok := parseUUID(request.PathValue("job_id"))
	if !ok {
		writeError(writer, http.StatusBadRequest, "job_id must be a UUID")
		return
	}
	result, err := a.store.GetJob(request.Context(), jobID)
	if errors.Is(err, ErrNotFound) {
		writeError(writer, http.StatusNotFound, "job not found")
		return
	}
	if err != nil {
		writeError(writer, http.StatusInternalServerError, "job lookup failed")
		return
	}
	writeJSON(writer, http.StatusOK, result)
}

func (a api) getAnalysis(writer http.ResponseWriter, request *http.Request) {
	reportID := request.PathValue("report_id")
	analysisVersion, ok := parseUUID(request.PathValue("analysis_version"))
	if !validText(reportID) || !ok {
		writeError(writer, http.StatusBadRequest, "report_id and analysis_version must be valid")
		return
	}
	result, err := a.store.GetAnalysis(request.Context(), reportID, analysisVersion)
	if errors.Is(err, ErrNotFound) {
		writeError(writer, http.StatusNotFound, "analysis version not found for report")
		return
	}
	if err != nil {
		writeError(writer, http.StatusInternalServerError, "analysis lookup failed")
		return
	}
	writeJSON(writer, http.StatusOK, result)
}

func createdStatus(created bool, createdCode int) int {
	if created {
		return createdCode
	}
	return http.StatusOK
}
