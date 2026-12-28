package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"mime"
	"net"
	"net/http"
	"regexp"
	"strings"
	"time"
	"unicode/utf8"
)

const maxBodyBytes = 2 * 1024 * 1024

var (
	ErrConflict = errors.New("conflict")
	ErrNotFound = errors.New("not found")
	acnPattern  = regexp.MustCompile(`^[0-9]+$`)
	hashPattern = regexp.MustCompile(`^[0-9a-f]{64}$`)
	uuidPattern = regexp.MustCompile(`(?i)^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)
)

type analysisInput struct {
	SchemaVersion    json.RawMessage `json:"schema_version,omitempty"`
	ReportID         string          `json:"report_id"`
	GroupID          string          `json:"group_id"`
	NarrativeVersion string          `json:"narrative_version"`
	NarrativeSHA256  string          `json:"narrative_sha256"`
	Narrative        string          `json:"narrative"`
}

type importRequest struct {
	ACN            string        `json:"acn"`
	SourceRevision string        `json:"source_revision"`
	Input          analysisInput `json:"input"`
}

type scheduleRequest struct {
	NarrativeVersion string `json:"narrative_version"`
	ProfileID        string `json:"profile_id"`
}

type narrativeVersion struct {
	ReportID         string `json:"report_id"`
	NarrativeVersion string `json:"narrative_version"`
	NarrativeSHA256  string `json:"narrative_sha256"`
}

type job struct {
	JobID            string     `json:"job_id"`
	ReportID         string     `json:"report_id"`
	NarrativeVersion string     `json:"narrative_version"`
	ProfileID        string     `json:"profile_id"`
	State            string     `json:"state"`
	AttemptCount     int        `json:"attempt_count"`
	MaxAttempts      int        `json:"max_attempts"`
	CreatedAt        time.Time  `json:"created_at"`
	UpdatedAt        time.Time  `json:"updated_at"`
	AvailableAt      time.Time  `json:"available_at"`
	LeaseExpiresAt   *time.Time `json:"lease_expires_at"`
	LastError        *string    `json:"last_error"`
	AnalysisVersion  *string    `json:"analysis_version"`
}

type publishedAnalysis struct {
	JobID           string          `json:"job_id"`
	AnalysisVersion string          `json:"analysis_version"`
	Result          json.RawMessage `json:"result"`
}

func (input *analysisInput) UnmarshalJSON(body []byte) error {
	type wire analysisInput
	var decoded wire
	if err := decodeStrictJSON(body, &decoded, "schema_version", "report_id", "group_id", "narrative_version", "narrative_sha256", "narrative"); err != nil {
		return err
	}
	*input = analysisInput(decoded)
	return nil
}

func (input *importRequest) UnmarshalJSON(body []byte) error {
	type wire importRequest
	var decoded wire
	if err := decodeStrictJSON(body, &decoded, "acn", "source_revision", "input"); err != nil {
		return err
	}
	*input = importRequest(decoded)
	return nil
}

func (input *scheduleRequest) UnmarshalJSON(body []byte) error {
	type wire scheduleRequest
	var decoded wire
	if err := decodeStrictJSON(body, &decoded, "narrative_version", "profile_id"); err != nil {
		return err
	}
	*input = scheduleRequest(decoded)
	return nil
}

type store interface {
	Ping(context.Context) error
	Import(context.Context, importRequest) (narrativeVersion, bool, error)
	Schedule(context.Context, string, scheduleRequest) (job, bool, error)
	GetJob(context.Context, string) (job, error)
	GetAnalysis(context.Context, string, string) (publishedAnalysis, error)
}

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
	return mux
}

func validateImport(request importRequest) error {
	input := request.Input
	if !acnPattern.MatchString(request.ACN) || !validText(request.SourceRevision) {
		return errors.New("acn and source_revision are required")
	}
	if len(input.SchemaVersion) != 0 {
		var schemaVersion string
		if err := json.Unmarshal(input.SchemaVersion, &schemaVersion); err != nil || schemaVersion != "analysis-input.v1" {
			return errors.New("schema_version must be analysis-input.v1")
		}
	}
	if !validText(input.ReportID) || !validText(input.GroupID) || !validText(input.NarrativeVersion) || !validText(input.Narrative) {
		return errors.New("input does not satisfy analysis-input.v1")
	}
	if !hashPattern.MatchString(input.NarrativeSHA256) {
		return errors.New("narrative_sha256 must be a lowercase SHA-256 digest")
	}
	digest := sha256.Sum256([]byte(input.Narrative))
	if input.NarrativeSHA256 != hex.EncodeToString(digest[:]) {
		return errors.New("narrative_sha256 does not match narrative")
	}
	return nil
}

func validText(value string) bool {
	return strings.TrimSpace(value) != "" && utf8.ValidString(value) && !strings.ContainsRune(value, '\x00')
}

func decodeStrictJSON(body []byte, target any, fields ...string) error {
	var object map[string]json.RawMessage
	if err := json.Unmarshal(body, &object); err != nil {
		return err
	}
	allowed := make(map[string]bool, len(fields))
	for _, field := range fields {
		allowed[field] = true
	}
	for field := range object {
		if !allowed[field] {
			return fmt.Errorf("unknown field %q", field)
		}
	}
	return json.Unmarshal(body, target)
}

func parseListenAddress(address string) (string, error) {
	host, port, err := net.SplitHostPort(address)
	if err != nil || port == "" {
		return "", errors.New("listen address must include an IP and port")
	}
	ip := net.ParseIP(host)
	if ip == nil || !ip.IsLoopback() {
		return "", errors.New("listen address must use a loopback IP")
	}
	return net.JoinHostPort(host, port), nil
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
	if !decodeBody(writer, request, &input) {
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
	status := http.StatusCreated
	if !created {
		status = http.StatusOK
	}
	writeJSON(writer, status, result)
}

func (a api) scheduleAnalysis(writer http.ResponseWriter, request *http.Request) {
	reportID := request.PathValue("report_id")
	if !validText(reportID) {
		writeError(writer, http.StatusBadRequest, "report_id is required")
		return
	}
	var input scheduleRequest
	if !decodeBody(writer, request, &input) {
		return
	}
	if !validText(input.NarrativeVersion) || !validText(input.ProfileID) {
		writeError(writer, http.StatusBadRequest, "narrative_version and profile_id are required")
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
	status := http.StatusAccepted
	if !created {
		status = http.StatusOK
	}
	writeJSON(writer, status, result)
}

func (a api) getJob(writer http.ResponseWriter, request *http.Request) {
	jobID := request.PathValue("job_id")
	if !uuidPattern.MatchString(jobID) {
		writeError(writer, http.StatusBadRequest, "job_id must be a UUID")
		return
	}
	result, err := a.store.GetJob(request.Context(), strings.ToLower(jobID))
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
	analysisVersion := request.PathValue("analysis_version")
	if !validText(reportID) || !uuidPattern.MatchString(analysisVersion) {
		writeError(writer, http.StatusBadRequest, "report_id and analysis_version must be valid")
		return
	}
	result, err := a.store.GetAnalysis(request.Context(), reportID, strings.ToLower(analysisVersion))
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

func decodeBody(writer http.ResponseWriter, request *http.Request, target any) bool {
	mediaType, _, err := mime.ParseMediaType(request.Header.Get("Content-Type"))
	if err != nil || mediaType != "application/json" {
		writeError(writer, http.StatusUnsupportedMediaType, "content-type must be application/json")
		return false
	}
	body, err := io.ReadAll(io.LimitReader(request.Body, maxBodyBytes+1))
	if err != nil {
		writeError(writer, http.StatusBadRequest, "request body could not be read")
		return false
	}
	if len(body) > maxBodyBytes {
		writeError(writer, http.StatusRequestEntityTooLarge, "request body exceeds the size limit")
		return false
	}
	if !utf8.Valid(body) {
		writeError(writer, http.StatusBadRequest, "request body must be valid UTF-8")
		return false
	}
	if hasInvalidSurrogateEscape(body) {
		writeError(writer, http.StatusBadRequest, "request body contains invalid Unicode")
		return false
	}
	decoder := json.NewDecoder(strings.NewReader(string(body)))
	decoder.DisallowUnknownFields()
	if err := decoder.Decode(target); err != nil {
		writeError(writer, http.StatusBadRequest, fmt.Sprintf("invalid JSON request: %v", err))
		return false
	}
	if err := decoder.Decode(new(any)); !errors.Is(err, io.EOF) {
		writeError(writer, http.StatusBadRequest, "request body must contain exactly one JSON value")
		return false
	}
	return true
}

func hasInvalidSurrogateEscape(body []byte) bool {
	for index := 0; index < len(body); index++ {
		if body[index] != '"' {
			continue
		}
		for index++; index < len(body) && body[index] != '"'; index++ {
			if body[index] != '\\' {
				continue
			}
			index++
			if index >= len(body) || body[index] != 'u' {
				continue
			}
			code, ok := unicodeEscape(body, index+1)
			if !ok {
				return true
			}
			index += 4
			if code >= 0xdc00 && code <= 0xdfff {
				return true
			}
			if code < 0xd800 || code > 0xdbff {
				continue
			}
			if index+6 >= len(body) || body[index+1] != '\\' || body[index+2] != 'u' {
				return true
			}
			low, ok := unicodeEscape(body, index+3)
			if !ok || low < 0xdc00 || low > 0xdfff {
				return true
			}
			index += 6
		}
	}
	return false
}

func unicodeEscape(body []byte, start int) (uint16, bool) {
	if start+4 > len(body) {
		return 0, false
	}
	var code uint16
	for _, digit := range body[start : start+4] {
		code <<= 4
		switch {
		case digit >= '0' && digit <= '9':
			code |= uint16(digit - '0')
		case digit >= 'a' && digit <= 'f':
			code |= uint16(digit-'a') + 10
		case digit >= 'A' && digit <= 'F':
			code |= uint16(digit-'A') + 10
		default:
			return 0, false
		}
	}
	return code, true
}

func writeJSON(writer http.ResponseWriter, status int, response any) {
	writer.Header().Set("Content-Type", "application/json; charset=utf-8")
	writer.WriteHeader(status)
	_ = json.NewEncoder(writer).Encode(response)
}

func writeError(writer http.ResponseWriter, status int, message string) {
	writeJSON(writer, status, map[string]string{"error": message})
}
