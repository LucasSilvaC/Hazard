package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"testing"
)

func TestValidateImportAcceptsExactUTF8NarrativeHash(t *testing.T) {
	narrative := "Painel solto. Ação realizada."
	digest := sha256.Sum256([]byte(narrative))
	request := importRequest{
		ACN:            "1000001",
		SourceRevision: "rev-1",
		Input: analysisInput{
			SchemaVersion:    json.RawMessage(`"analysis-input.v1"`),
			ReportID:         "report-1",
			GroupID:          "group-1",
			NarrativeVersion: "v1",
			NarrativeSHA256:  hex.EncodeToString(digest[:]),
			Narrative:        narrative,
		},
	}

	if err := validateImport(request); err != nil {
		t.Fatalf("validateImport() error = %v", err)
	}
}

func TestValidateImportRejectsNarrativeHashMismatch(t *testing.T) {
	request := importRequest{
		ACN:            "1000001",
		SourceRevision: "rev-1",
		Input: analysisInput{
			SchemaVersion:    json.RawMessage(`"analysis-input.v1"`),
			ReportID:         "1000001",
			GroupID:          "1000001",
			NarrativeVersion: "v1",
			NarrativeSHA256:  "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
			Narrative:        "Painel solto.",
		},
	}

	if err := validateImport(request); err == nil {
		t.Fatal("validateImport() accepted a mismatched hash")
	}
}

func TestValidateImportRejectsNUL(t *testing.T) {
	request := importRequest{
		ACN:            "1000002",
		SourceRevision: "rev-1",
		Input: analysisInput{
			SchemaVersion:    json.RawMessage(`"analysis-input.v1"`),
			ReportID:         "report-1",
			GroupID:          "group-1",
			NarrativeVersion: "v1",
			NarrativeSHA256:  "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
			Narrative:        "Painel\x00 solto.",
		},
	}

	if err := validateImport(request); err == nil {
		t.Fatal("validateImport() accepted NUL")
	}
}

func TestValidateImportAllowsReplacementRuneInNarrative(t *testing.T) {
	narrative := "Narrativa com caractere de substituição: \uFFFD"
	digest := sha256.Sum256([]byte(narrative))
	request := importRequest{
		ACN:            "1000001",
		SourceRevision: "rev-1",
		Input: analysisInput{
			ReportID:         "report-1",
			GroupID:          "group-1",
			NarrativeVersion: "v1",
			NarrativeSHA256:  hex.EncodeToString(digest[:]),
			Narrative:        narrative,
		},
	}

	if err := validateImport(request); err != nil {
		t.Fatalf("validateImport() rejected valid Unicode: %v", err)
	}
}

func TestValidateImportRejectsExplicitEmptySchemaVersion(t *testing.T) {
	request := importRequest{
		ACN:            "1000001",
		SourceRevision: "rev-1",
		Input: analysisInput{
			SchemaVersion:    json.RawMessage(`""`),
			ReportID:         "report-1",
			GroupID:          "group-1",
			NarrativeVersion: "v1",
			NarrativeSHA256:  "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
			Narrative:        "Painel solto.",
		},
	}

	if err := validateImport(request); err == nil {
		t.Fatal("validateImport() accepted an explicit empty schema version")
	}
}

func TestParseListenAddressRequiresLoopbackIP(t *testing.T) {
	if _, err := parseListenAddress("0.0.0.0:8080"); err == nil {
		t.Fatal("parseListenAddress() accepted a non-loopback address")
	}
	if _, err := parseListenAddress("127.0.0.1:8080"); err != nil {
		t.Fatalf("parseListenAddress() error = %v", err)
	}
	if _, err := parseListenAddress("[::1]:8080"); err != nil {
		t.Fatalf("parseListenAddress() rejected IPv6 loopback: %v", err)
	}
}

func TestConfiguredAddressDefaultsAndValidatesPort(t *testing.T) {
	address, err := configuredAddress("")
	if err != nil || address != "127.0.0.1:8080" {
		t.Fatalf("configuredAddress(\"\") = (%q, %v), want (\"127.0.0.1:8080\", nil)", address, err)
	}
	for _, invalid := range []string{"0.0.0.0:8080", "127.0.0.1:0", "127.0.0.1:65536", "127.0.0.1:abc"} {
		if _, err := configuredAddress(invalid); err == nil {
			t.Fatalf("configuredAddress(%q) accepted invalid address", invalid)
		}
	}
}

func TestSurrogateValidationRejectsUnpairedEscapesAndAcceptsValidPairs(t *testing.T) {
	for _, scenario := range []struct {
		name    string
		body    string
		invalid bool
	}{
		{"unpaired high", `{"text":"\ud800"}`, true},
		{"unpaired low", `{"text":"\udc00"}`, true},
		{"truncated escape", `{"text":"\ud8"}`, true},
		{"high followed by plain char", `{"text":"\ud800a"}`, true},
		{"high followed by non-low escape", `{"text":"\ud800\u0041"}`, true},
		{"pair", `{"text":"\ud83d\ude80"}`, false},
		{"plain unicode escape", `{"text":"\u0041"}`, false},
		{"escaped slash", `{"text":"\\ud800"}`, false},
	} {
		t.Run(scenario.name, func(t *testing.T) {
			if got := hasInvalidSurrogateEscape([]byte(scenario.body)); got != scenario.invalid {
				t.Fatalf("hasInvalidSurrogateEscape() = %v, want %v", got, scenario.invalid)
			}
		})
	}
}
