package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"mime"
	"net/http"
	"slices"
	"unicode/utf8"
)

const maxBodyBytes = 2 * 1024 * 1024

func decodeJSONBody(request *http.Request, target any) (int, error) {
	mediaType, _, err := mime.ParseMediaType(request.Header.Get("Content-Type"))
	if err != nil || mediaType != "application/json" {
		return http.StatusUnsupportedMediaType, errors.New("content-type must be application/json")
	}
	body, status, err := readBoundedUTF8Body(request.Body)
	if err != nil {
		return status, err
	}
	decoder := json.NewDecoder(bytes.NewReader(body))
	decoder.DisallowUnknownFields()
	if err := decoder.Decode(target); err != nil {
		return http.StatusBadRequest, fmt.Errorf("invalid JSON request: %w", err)
	}
	if err := decoder.Decode(new(any)); !errors.Is(err, io.EOF) {
		return http.StatusBadRequest, errors.New("request body must contain exactly one JSON value")
	}
	return http.StatusOK, nil
}

func readBoundedUTF8Body(reader io.Reader) ([]byte, int, error) {
	body, err := io.ReadAll(io.LimitReader(reader, maxBodyBytes+1))
	if err != nil {
		return nil, http.StatusBadRequest, errors.New("request body could not be read")
	}
	if len(body) > maxBodyBytes {
		return nil, http.StatusRequestEntityTooLarge, errors.New("request body exceeds the size limit")
	}
	if !utf8.Valid(body) {
		return nil, http.StatusBadRequest, errors.New("request body must be valid UTF-8")
	}
	if hasInvalidSurrogateEscape(body) {
		return nil, http.StatusBadRequest, errors.New("request body contains invalid Unicode")
	}
	return body, http.StatusOK, nil
}

func decodeStrictJSON(body []byte, target any, allowedFields ...string) error {
	var object map[string]json.RawMessage
	if err := json.Unmarshal(body, &object); err != nil {
		return err
	}
	for field := range object {
		if !slices.Contains(allowedFields, field) {
			return fmt.Errorf("unknown field %q", field)
		}
	}
	return json.Unmarshal(body, target)
}

func hasInvalidSurrogateEscape(body []byte) bool {
	for index := 0; index < len(body); index++ {
		if body[index] != '"' {
			continue
		}
		nextIndex, invalid := scanStringForInvalidSurrogate(body, index+1)
		if invalid {
			return true
		}
		index = nextIndex
	}
	return false
}

func scanStringForInvalidSurrogate(body []byte, start int) (int, bool) {
	for index := start; index < len(body); index++ {
		if body[index] == '"' {
			return index, false
		}
		if body[index] != '\\' {
			continue
		}
		if index+1 >= len(body) {
			return index, false
		}
		if body[index+1] != 'u' {
			index++
			continue
		}
		nextIndex, invalid := validateUnicodeEscape(body, index+2)
		if invalid {
			return index, true
		}
		index = nextIndex
	}
	return len(body), false
}

func validateUnicodeEscape(body []byte, start int) (int, bool) {
	code, ok := parseHexCodeUnit(body, start)
	if !ok || isLowSurrogate(code) {
		return start, true
	}
	if !isHighSurrogate(code) {
		return start + 3, false
	}
	lowPrefix := start + 4
	if lowPrefix+6 > len(body) || body[lowPrefix] != '\\' || body[lowPrefix+1] != 'u' {
		return start, true
	}
	low, ok := parseHexCodeUnit(body, lowPrefix+2)
	if !ok || !isLowSurrogate(low) {
		return start, true
	}
	return lowPrefix + 5, false
}

func isHighSurrogate(code uint16) bool {
	return code >= 0xd800 && code <= 0xdbff
}

func isLowSurrogate(code uint16) bool {
	return code >= 0xdc00 && code <= 0xdfff
}

func parseHexCodeUnit(body []byte, start int) (uint16, bool) {
	if start+4 > len(body) {
		return 0, false
	}
	var code uint16
	for _, digit := range body[start : start+4] {
		nibble, ok := parseHexDigit(digit)
		if !ok {
			return 0, false
		}
		code = (code << 4) | nibble
	}
	return code, true
}

func parseHexDigit(digit byte) (uint16, bool) {
	switch {
	case digit >= '0' && digit <= '9':
		return uint16(digit - '0'), true
	case digit >= 'a' && digit <= 'f':
		return uint16(digit-'a') + 10, true
	case digit >= 'A' && digit <= 'F':
		return uint16(digit-'A') + 10, true
	default:
		return 0, false
	}
}

func writeJSON(writer http.ResponseWriter, status int, response any) {
	payload, err := json.Marshal(response)
	if err != nil {
		writer.Header().Set("Content-Type", "application/json; charset=utf-8")
		writer.WriteHeader(http.StatusInternalServerError)
		_, _ = writer.Write([]byte("{\"error\":\"response encoding failed\"}\n"))
		return
	}
	payload = append(payload, '\n')
	writer.Header().Set("Content-Type", "application/json; charset=utf-8")
	writer.WriteHeader(status)
	_, _ = writer.Write(payload)
}

func writeError(writer http.ResponseWriter, status int, message string) {
	writeJSON(writer, status, map[string]string{"error": message})
}
