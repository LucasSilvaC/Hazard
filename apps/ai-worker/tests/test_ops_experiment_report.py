import copy
import hashlib
import json

import pytest

from hazard_ops.single_call import SingleCallEngine
from hazard_worker.batch import result_provenance
from hazard_worker.contracts import make_input
from hazard_worker.inference import InferenceReply
from scripts.report_experiment import planned_provenances, registered_provenance, validate_frozen_provenance


class Client:
    metadata = {"provider": "synthetic_test_double", "model": "fixture"}

    def generate(self, request, similar_cases, feedback=None):
        return InferenceReply({}, {})


def write_start(directory, arm, provenance, protocol_hash="protocol-hash", segment="first"):
    path = directory / f"{arm}-{segment}-start.json"
    path.write_text(json.dumps({"provenance": provenance, "protocol_sha256": protocol_hash,
                                "initial_cache": "empty", "resume": segment != "first"}), encoding="utf-8")
    return path


def single_result():
    request = make_input("synthetic-report", "synthetic-group", "v1", "Panel was loose.")
    return SingleCallEngine(Client()).run(request)


def test_report_rejects_homogeneous_results_with_prompt_different_from_registered_start(tmp_path):
    result = single_result()
    expected = result_provenance(result)
    write_start(tmp_path, "single", expected)
    altered = result.model_copy(update={"prompt_version": "unregistered-prompt"}).model_dump()
    with pytest.raises(ValueError, match="provenance"):
        registered_provenance(tmp_path, "single_call", [altered], "protocol-hash", expected)


def test_report_requires_start_registration_before_scoring_new_results(tmp_path):
    result = single_result()
    with pytest.raises(ValueError, match="start"):
        registered_provenance(tmp_path, "single_call", [result.model_dump()],
                              "protocol-hash", result_provenance(result))


@pytest.mark.parametrize("mutation", ["prompt_version", "protocol_sha256"])
def test_report_rejects_resume_segment_with_changed_registration(tmp_path, mutation):
    result = single_result()
    expected = result_provenance(result)
    write_start(tmp_path, "single", expected)
    changed = copy.deepcopy(expected)
    if mutation == "prompt_version":
        changed["prompt_version"] = "changed"
    write_start(tmp_path, "single", changed,
                protocol_hash="different" if mutation == "protocol_sha256" else "protocol-hash", segment="second")
    with pytest.raises(ValueError, match="provenance|protocol"):
        registered_provenance(tmp_path, "single_call", [result.model_dump()], "protocol-hash", expected)


@pytest.mark.parametrize("arm,prefix", [("single_call", "single"), ("budget_local", "budget")])
def test_report_binds_every_homogeneous_segment_start_as_hashed_input(tmp_path, arm, prefix):
    result = single_result()
    expected = result_provenance(result)
    starts = [write_start(tmp_path, prefix, expected, segment=segment) for segment in ("first", "second")]
    actual = registered_provenance(tmp_path, arm, [result.model_dump()], "protocol-hash", expected)
    assert actual == {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in starts}


def frozen_configuration():
    settings = {"base_url": "http://localhost:11434", "timeout_seconds": 600,
                "inference": {"model": "fixture", "digest": "model-digest", "server_version": "server-v1"},
                "embedding": {"model": "embedding", "digest": "embed-digest", "server_version": "server-v1"},
                "generation": {"temperature": 0, "seed": 42, "num_ctx": 32768, "num_predict": 1800},
                "graph": {"max_corrections": 1, "provider_retries": 1, "retrieval_k": 3}}
    frozen = {"graph_version": "fixed.v3", "prompt_version": "prompt.v3", "prompt_sha256": "prompt-hash",
              "configuration": settings, "index_sha256": "index-hash", "baseline_sha256": "baseline-hash"}
    provenance = {key: frozen[key] for key in ("graph_version", "prompt_version", "prompt_sha256")}
    provenance.update(graph_config=copy.deepcopy(settings["graph"]),
                      inference_config=settings["inference"] | {"generation": copy.deepcopy(settings["generation"]),
                      "endpoint": settings["base_url"], "timeout_seconds": settings["timeout_seconds"], "think": False},
                      index={"index_sha256": "index-hash", "embedding": copy.deepcopy(settings["embedding"])})
    return frozen, provenance


@pytest.mark.parametrize("field", ["prompt_version", "prompt_sha256", "graph_version"])
def test_report_rejects_fixed_graph_that_differs_from_frozen_protocol(field):
    frozen, provenance = frozen_configuration()
    provenance[field] = "changed"
    with pytest.raises(ValueError, match="frozen"):
        validate_frozen_provenance(provenance, frozen, "baseline-hash")


@pytest.mark.parametrize("field", ["graph_config", "model", "digest", "server_version", "generation",
                                  "endpoint", "timeout_seconds", "think", "index", "embedding", "baseline"])
def test_report_rejects_model_index_or_parameters_that_differ_from_frozen_protocol(field):
    frozen, provenance = frozen_configuration()
    baseline_hash = "baseline-hash"
    if field == "graph_config":
        provenance["graph_config"]["retrieval_k"] = 2
    elif field == "index":
        provenance["index"]["index_sha256"] = "changed"
    elif field == "embedding":
        provenance["index"]["embedding"]["digest"] = "changed"
    elif field == "baseline":
        baseline_hash = "changed"
    else:
        provenance["inference_config"][field] = "changed"
    with pytest.raises(ValueError, match="frozen"):
        validate_frozen_provenance(provenance, frozen, baseline_hash)


def test_report_accepts_unchanged_frozen_configuration():
    frozen, provenance = frozen_configuration()
    validate_frozen_provenance(provenance, frozen, "baseline-hash")


def test_empty_arm_does_not_invent_a_registration(tmp_path):
    assert registered_provenance(tmp_path, "single_call", [], "protocol-hash", {}) == {}


def test_result_and_start_cannot_jointly_override_protocol_derived_configuration(tmp_path):
    result = single_result()
    expected = result_provenance(result)
    changed = result.model_copy(update={"prompt_version": "jointly-changed"})
    write_start(tmp_path, "single", result_provenance(changed))
    with pytest.raises(ValueError, match="provenance"):
        registered_provenance(tmp_path, "single_call", [changed.model_dump()], "protocol-hash", expected)


def test_planned_new_arms_preserve_fixed_model_and_prompt_without_mutating_historical_configuration():
    _, fixed = frozen_configuration()
    original = copy.deepcopy(fixed)
    protocol = {"budget": {"per_call_cap": "0", "limit": "0"},
                "prices": {"currency": "USD", "version": "free.v1",
                           "input_per_million": "0", "output_per_million": "0"}}
    planned = planned_provenances(fixed, protocol)
    assert fixed == original
    assert planned["single_call"]["inference_config"] == fixed["inference_config"]
    assert planned["single_call"]["graph_config"] == {"max_corrections": 0, "provider_retries": 0, "retrieval_k": 0}
    assert planned["single_call"]["index"] == {"kind": "none", "version": "single-call.v1"}
    operations = planned["budget_local"]["inference_config"]["operations"]
    assert operations["rate_card"] == protocol["prices"]
    assert operations["namespace"] == {"graph_version": "fixed.v3", "prompt_sha256": "prompt-hash",
                                        "index_version": "index-hash"}
    assert planned["budget_local"]["prompt_version"] == fixed["prompt_version"]
    assert planned["budget_local"]["index"] == fixed["index"]
