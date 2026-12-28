import hashlib

from pydantic import ValidationError

from hazard_worker.contracts import AnalysisInput, AnalysisProposal, ValidationIssue, ValidationReport


def validate_input(raw) -> AnalysisInput:
    request = AnalysisInput.model_validate(raw)
    if hashlib.sha256(request.narrative.encode("utf-8")).hexdigest() != request.narrative_sha256:
        raise ValueError("narrative_sha256 does not identify the exact UTF-8 narrative.")
    return request


def validate_proposal(request: AnalysisInput, raw) -> ValidationReport:
    request = validate_input(request)
    try:
        proposal = AnalysisProposal.model_validate_json(raw) if isinstance(raw, (str, bytes)) else AnalysisProposal.model_validate(raw)
    except ValidationError as error:
        return ValidationReport(proposal=None, issues=[
            ValidationIssue(code="schema_invalid", path=".".join(map(str, detail["loc"])), message=detail["msg"])
            for detail in error.errors(include_input=False, include_url=False)
        ])
    issues = []
    if proposal.disposition == "determined" and proposal.classification is None:
        issues.append(ValidationIssue(
            code="classification_missing", path="classification",
            message="A determined proposal requires a classification with evidence.",
        ))
    for field in ("report_id", "narrative_version", "narrative_sha256"):
        if getattr(proposal, field) != getattr(request, field):
            issues.append(ValidationIssue(
                code="narrative_identity_mismatch", path=field,
                message="The proposal identifies a different narrative or version.",
            ))
    claims = [("classification", proposal.classification)] if proposal.classification else []
    claims.extend((f"factors.{index}", factor) for index, factor in enumerate(proposal.factors))
    for path, claim in claims:
        for index, evidence in enumerate(claim.evidence):
            if (evidence.start is None) != (evidence.end is None):
                issues.append(ValidationIssue(
                    code="offset_pair_required", path=f"{path}.evidence.{index}",
                    message="Both start and end must be provided, or both omitted.",
                ))
            if evidence.quote not in request.narrative:
                issues.append(ValidationIssue(
                    code="quote_not_found", path=f"{path}.evidence.{index}",
                    message="The quoted text does not occur in the input narrative.",
                ))
            if evidence.start is not None and evidence.end is not None:
                if not 0 <= evidence.start < evidence.end <= len(request.narrative) or request.narrative[evidence.start:evidence.end] != evidence.quote:
                    issues.append(ValidationIssue(
                        code="offset_mismatch", path=f"{path}.evidence.{index}",
                        message="Offsets must delimit the exact quote in Unicode code points.",
                    ))
    return ValidationReport(proposal=proposal, issues=issues)
