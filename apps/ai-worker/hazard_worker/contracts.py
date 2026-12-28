import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


PrimaryProblem = Literal[
    "Human Factors", "Aircraft", "Procedure", "Company Policy", "Documentation",
    "Parts and Tools", "Other Operations",
]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")


class NarrativeReference(Contract):
    report_id: str = Field(min_length=1, pattern=r"\S")
    group_id: str = Field(min_length=1, pattern=r"\S")
    narrative_version: str = Field(min_length=1, pattern=r"\S")
    narrative_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class AnalysisInput(NarrativeReference):
    schema_version: Literal["analysis-input.v1"] = "analysis-input.v1"
    narrative: str = Field(min_length=1, pattern=r"\S")


class Evidence(Contract):
    quote: str = Field(min_length=1, pattern=r"\S")
    start: int | None = Field(default=None, ge=0)
    end: int | None = Field(default=None, ge=0)


class Classification(Contract):
    label: PrimaryProblem
    evidence: list[Evidence] = Field(min_length=1)


class Factor(Contract):
    statement: str = Field(min_length=1, pattern=r"\S")
    evidence: list[Evidence] = Field(min_length=1)


class AnalysisProposal(Contract):
    schema_version: Literal["analysis-proposal.v1"] = "analysis-proposal.v1"
    report_id: str = Field(min_length=1, pattern=r"\S")
    narrative_version: str = Field(min_length=1, pattern=r"\S")
    narrative_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    disposition: Literal["determined", "ambiguous", "insufficient_evidence"]
    classification: Classification | None
    factors: list[Factor]
    uncertainty_reasons: list[str]


class ValidationIssue(Contract):
    code: str
    path: str
    message: str


class ValidationReport(Contract):
    proposal: AnalysisProposal | None
    issues: list[ValidationIssue]
    evidence_semantics: Literal["not_assessed"] = "not_assessed"

    @property
    def valid(self) -> bool:
        return self.proposal is not None and not self.issues


class AnalysisResult(Contract):
    schema_version: Literal["analysis-result.v1"] = "analysis-result.v1"
    execution_id: str = Field(min_length=1, pattern=r"\S")
    input: NarrativeReference
    graph_version: str = Field(min_length=1, pattern=r"\S")
    graph_config: dict
    prompt_version: str = Field(min_length=1, pattern=r"\S")
    prompt_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    inference_config: dict
    retrieval: dict
    status: Literal["completed", "review_required", "technical_failure"]
    published: AnalysisProposal | None
    review_reasons: list[str]
    errors: list[dict]
    attempts: list[dict]
    evidence_semantics: Literal["not_assessed"] = "not_assessed"

    @model_validator(mode="after")
    def validate_publication(self):
        if self.status == "completed":
            if self.published is None or self.published.disposition != "determined" or self.published.classification is None:
                raise ValueError("A completed result requires a determined published classification.")
            if self.published.uncertainty_reasons or self.review_reasons:
                raise ValueError("A completed result cannot contain unresolved uncertainty or review reasons.")
            if any(getattr(self.published, field) != getattr(self.input, field) for field in ("report_id", "narrative_version", "narrative_sha256")):
                raise ValueError("Published proposal identity differs from the result input.")
        elif self.published is not None:
            raise ValueError("Inconclusive and technical results cannot publish claims.")
        if self.status == "review_required" and not self.review_reasons:
            raise ValueError("A review reason is required for an inconclusive result.")
        if self.status == "technical_failure" and not self.errors:
            raise ValueError("A technical error is required for a technical failure.")
        return self


def make_input(report_id: str, group_id: str, narrative_version: str, narrative: str) -> AnalysisInput:
    return AnalysisInput(
        report_id=report_id,
        group_id=group_id,
        narrative_version=narrative_version,
        narrative=narrative,
        narrative_sha256=hashlib.sha256(narrative.encode("utf-8")).hexdigest(),
    )


def export_schemas(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for contract in (AnalysisInput, AnalysisProposal, AnalysisResult):
        version = contract.model_fields["schema_version"].default
        schema = contract.model_json_schema()
        schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
        schema["$id"] = f"urn:hazard:{version}"
        path = directory / f"{version}.json"
        path.write_text(json.dumps(schema, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        paths.append(path)
    return paths
