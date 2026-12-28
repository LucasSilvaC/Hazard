import hashlib
import json
from collections import Counter
from typing import get_args

from hazard_worker.benchmark import ABSTAIN, score_predictions, uniform_configuration
from hazard_worker.contracts import AnalysisResult, NarrativeReference, PrimaryProblem
from hazard_worker.validation import validate_input, validate_proposal


def fingerprint(content):
    encoded = json.dumps(content, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def reference(request):
    return {name: getattr(request, name) for name in NarrativeReference.model_fields}


def validated_entries(requests, results):
    requests = [validate_input(request) for request in requests]
    expected = {request.report_id: request for request in requests}
    if not requests or len(expected) != len(requests):
        raise ValueError("Expected requests must be nonempty and unique")
    indexed = {}
    executions = set()
    for raw in results:
        result = AnalysisResult.model_validate(raw)
        identifier = result.input.report_id
        if identifier not in expected or identifier in indexed or result.execution_id in executions:
            raise ValueError("Unknown or duplicate result identity")
        if result.input.model_dump() != reference(expected[identifier]):
            raise ValueError("Result narrative identity differs from the supplied request")
        if result.published is not None and not validate_proposal(expected[identifier], result.published).valid:
            raise ValueError("Published evidence failed literal revalidation")
        indexed[identifier] = result
        executions.add(result.execution_id)
    return requests, indexed


def evaluate(requests, results, labels):
    requests, indexed = validated_entries(requests, results)
    classes = list(get_args(PrimaryProblem))
    if not isinstance(labels, dict) or set(labels) != {request.report_id for request in requests}:
        raise ValueError("Labels must identify every expected request exactly once")
    if any(label not in classes for label in labels.values()):
        raise ValueError("Reference label lies outside taxonomy v0")
    configuration = uniform_configuration(indexed.values())
    targets = [labels[request.report_id] for request in requests]
    statuses = [indexed[request.report_id].status if request.report_id in indexed else "missing" for request in requests]
    predictions = [indexed[request.report_id].published.classification.label if status == "completed" else ABSTAIN
                   for request, status in zip(requests, statuses, strict=True)]
    cohort = sorted((reference(request) | {"target": labels[request.report_id]} for request in requests),
                    key=lambda entry: entry["report_id"])
    return {"schema_version": "phase-3-evaluation.v1", "expected": len(requests),
            "submitted": len(indexed), "status": "complete" if len(indexed) == len(requests) else "partial",
            "classes": classes, "cohort_sha256": fingerprint({"classes": classes, "references": cohort}),
            "configuration_sha256": fingerprint(configuration) if configuration is not None else None, "execution_ids": sorted(result.execution_id for result in indexed.values()), "metrics": score_predictions(targets, predictions, classes),
            "coverage": statuses.count("completed") / len(requests),
            "status_counts": {status: Counter(statuses)[status] for status in ("completed", "review_required", "technical_failure", "missing")},
            "factors": {"status": "not_assessed"}, "retrieval": {"status": "not_assessed"},
            "evidence_semantics": "not_assessed"}


REVIEW_DIMENSIONS = {
    "fidelity": "Does the analysis preserve the reporter's meaning, attribution and qualifications?",
    "support": "Are published claims supported by the current narrative, beyond literal quotation?",
    "relevance": "Are retrieved cases relevant analogies for the current reported circumstances?",
    "uncertainty": "Does the conclusion or abstention reflect the uncertainty supported by this narrative?",
}
RATING_SCALE = {"0": "unsupported or material error", "1": "partially supported or material omission",
                "2": "supported without material issue", "not_assessable": "insufficient material to assess"}


def prepare_reviews(requests, results, rubric_version="hazard-review.v1"):
    if not isinstance(rubric_version, str) or not rubric_version.strip():
        raise ValueError("A nonempty rubric version is required")
    requests, indexed = validated_entries(requests, results)
    forms = []
    for request in requests:
        result = indexed.get(request.report_id)
        if result is None:
            continue
        binding = {"reference": reference(request), "execution_id": result.execution_id,
                   "rubric_version": rubric_version,
                   "configuration_sha256": fingerprint(uniform_configuration([result]))}
        forms.append({"schema_version": "phase-3-review.v1", "review_id": fingerprint(binding), **binding,
                      "narrative": request.narrative, "analysis": result.model_dump(mode="json"),
                      "dimensions": REVIEW_DIMENSIONS.copy(), "rating_scale": RATING_SCALE.copy(),
                      "ratings": dict.fromkeys(REVIEW_DIMENSIONS),
                      "review_status": "unrated", "reviewer_id": None, "justification": None})
    return forms


def validated_forms(forms):
    indexed = {}
    for form in forms:
        if not isinstance(form, dict) or form.get("schema_version") != "phase-3-review.v1":
            raise ValueError("Review forms must use phase-3-review.v1")
        binding = {name: form.get(name) for name in ("reference", "execution_id", "rubric_version", "configuration_sha256")}
        if fingerprint(binding) != form.get("review_id") or form["review_id"] in indexed:
            raise ValueError("Duplicate or mismatched review binding")
        request = validate_input({**binding["reference"], "narrative": form.get("narrative")})
        _, results = validated_entries([request], [form.get("analysis")])
        result = results[request.report_id]
        if result.execution_id != binding["execution_id"] or fingerprint(uniform_configuration([result])) != binding["configuration_sha256"]:
            raise ValueError("Review configuration or execution identity differs")
        if form.get("dimensions") != REVIEW_DIMENSIONS or form.get("rating_scale") != RATING_SCALE:
            raise ValueError("Review dimensions or rating scale differ from this rubric")
        indexed[form["review_id"]] = form
    if not indexed:
        raise ValueError("At least one review form is required")
    if len({form["rubric_version"] for form in indexed.values()}) != 1:
        raise ValueError("Mixed rubric versions cannot be pooled")
    return indexed


def validated_ratings(records, forms):
    indexed = {}
    versions = set()
    for record in records:
        if not isinstance(record, dict) or set(record) != {"review_id", "dimension", "rating", "rater_version"}:
            raise ValueError("Each rating requires review_id, dimension, rating and rater_version")
        identifier, dimension = record["review_id"], record["dimension"]
        if not isinstance(identifier, str) or not isinstance(dimension, str):
            raise ValueError("Rating identifiers must be strings")
        key = (identifier, dimension)
        if identifier not in forms or dimension not in REVIEW_DIMENSIONS or key in indexed:
            raise ValueError("Unknown or duplicate rating identity")
        score = record["rating"]
        if not (type(score) is int and 0 <= score <= 2) and score != "not_assessable":
            raise ValueError("Rating must be 0, 1, 2 or not_assessable")
        if not isinstance(record["rater_version"], str) or not record["rater_version"].strip():
            raise ValueError("Ratings must identify the rater configuration version")
        indexed[key] = score
        versions.add(record["rater_version"])
    if len(versions) > 1:
        raise ValueError("Mixed rater versions cannot be pooled")
    return indexed, next(iter(versions), None)


def agreement_scores(pairs):
    matrix = [[0] * 3 for _ in range(3)]
    for human, judge in pairs:
        matrix[human][judge] += 1
    total = len(pairs)
    observed = sum(matrix[index][index] for index in range(3)) / total if total else None
    expected = sum(sum(matrix[index]) * sum(row[index] for row in matrix) for index in range(3)) / total ** 2 if total else None
    kappa = (observed - expected) / (1 - expected) if expected is not None and expected != 1 else None
    return {"numeric_pairs": total, "confusion_matrix": matrix, "score_order": [0, 1, 2],
            "exact_agreement": observed, "cohen_kappa": kappa}


def evaluate_agreement(forms, human_ratings, judge_ratings):
    forms = validated_forms(forms)
    human, human_version = validated_ratings(human_ratings, forms)
    judge, judge_version = validated_ratings(judge_ratings, forms)
    expected = {(identifier, dimension) for identifier in forms for dimension in REVIEW_DIMENSIONS}
    paired = human.keys() & judge.keys()
    numeric = {key for key in paired if type(human[key]) is int and type(judge[key]) is int}
    dimensions = {dimension: agreement_scores([(human[key], judge[key]) for key in sorted(numeric) if key[1] == dimension])
                  for dimension in REVIEW_DIMENSIONS}
    return {"schema_version": "phase-3-agreement.v1", "expected_ratings": len(expected),
            "review_forms": len(forms), "rubric_version": next(iter(forms.values()))["rubric_version"],
            "human_version": human_version, "judge_version": judge_version,
            "numeric_pairs": len(numeric), "paired_coverage": len(numeric) / len(expected),
            "submitted_pairs": len(paired), "not_assessable_pairs": len(paired - numeric),
            "missing_human": len(expected - human.keys()), "missing_judge": len(expected - judge.keys()),
            "dimensions": dimensions, "calibration_status": "not_established",
            "limitations": "Descriptive agreement only; no acceptance threshold or independent calibration has been established."}



def label_sets(collection):
    if not isinstance(collection, dict):
        raise ValueError("Annotations and predictions must be mappings")
    result = {}
    for identifier, labels in collection.items():
        if not isinstance(identifier, str) or not identifier.strip() or not isinstance(labels, (list, tuple, set)):
            raise ValueError("Each query requires a unique identifier and an explicit label collection")
        if any(not isinstance(label, str) or not label.strip() for label in labels) or len(labels) != len(set(labels)):
            raise ValueError("Annotation labels must be nonempty and unique")
        result[identifier] = set(labels)
    return result


def score_factor_sets(predictions, references):
    predictions, references = label_sets(predictions), label_sets(references)
    if set(predictions) - set(references):
        raise ValueError("Factor predictions require explicit reference annotations for their queries")
    if not references:
        return {"status": "not_assessed", "annotated_queries": 0}
    matched = sum(len(predictions.get(identifier, set()) & labels) for identifier, labels in references.items())
    predicted = sum(len(labels) for labels in predictions.values())
    relevant = sum(len(labels) for labels in references.values())
    return {"status": "assessed", "match_mode": "exact externally annotated factor labels; no semantic inference",
            "annotated_queries": len(references), "missing_predictions": len(references.keys() - predictions.keys()),
            "true_positive": matched, "false_positive": predicted - matched, "false_negative": relevant - matched,
            "precision": matched / predicted if predicted else None,
            "recall": matched / relevant if relevant else None,
            "f1": 2 * matched / (predicted + relevant) if predicted + relevant else None}


def score_retrieval(rankings, relevance, k, exclusions=None):
    if type(k) is not int or k < 1:
        raise ValueError("Retrieval k must be a positive integer")
    relevance = label_sets(relevance)
    label_sets(rankings)
    exclusions = label_sets(exclusions or {})
    if set(rankings) - set(relevance) or set(exclusions) - set(relevance):
        raise ValueError("Rankings and exclusions require explicitly annotated queries")
    if any(not isinstance(ranking, (list, tuple)) for ranking in rankings.values()):
        raise ValueError("Retrieval rankings must preserve an explicit ordering")
    matched, relevant_count, recalls = 0, 0, []
    for identifier, relevant in relevance.items():
        excluded = exclusions.get(identifier, set()) | {identifier}
        if excluded & (relevant | set(rankings.get(identifier, []))):
            raise ValueError("Retrieval results or relevance contain an excluded report")
        if relevant:
            hits = len(set(rankings.get(identifier, [])[:k]) & relevant)
            matched += hits
            relevant_count += len(relevant)
            recalls.append(hits / len(relevant))
    return {"status": "assessed" if recalls else "not_assessed", "k": k,
            "annotated_queries": len(relevance), "eligible_queries": len(recalls),
            "queries_without_relevant": len(relevance) - len(recalls),
            "missing_rankings": len(relevance.keys() - rankings.keys()),
            "recall_at_k": sum(recalls) / len(recalls) if recalls else None,
            "micro_recall_at_k": matched / relevant_count if relevant_count else None,
            "relevance_scope": "Caller-supplied judgments only; completeness and specialist validity are not established."}
