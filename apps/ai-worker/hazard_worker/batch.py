import json
import os
import sys
from pathlib import Path

from hazard_worker.contracts import AnalysisResult, NarrativeReference
from hazard_worker.validation import validate_input, validate_proposal


def result_provenance(result):
    return {"graph_version": result.graph_version, "graph_config": result.graph_config,
            "prompt_version": result.prompt_version, "prompt_sha256": result.prompt_sha256,
            "inference_config": result.inference_config, "index": result.retrieval["index"]}


def read_results(path):
    with Path(path).open(encoding="utf-8") as stream:
        return [AnalysisResult.model_validate_json(line) for line in stream if line.strip()]


def validate_saved(result, request, provenance):
    reference = {name: getattr(request, name) for name in NarrativeReference.model_fields}
    if result.input.model_dump() != reference or result_provenance(result) != provenance:
        raise ValueError("Saved result narrative or configuration differs from this batch")
    if result.published and not validate_proposal(request, result.published).valid:
        raise ValueError("Saved result contains invalid published evidence")


def run_batch(engine, requests, output, resume=False):
    requests = [validate_input(request) for request in requests]
    expected = {request.report_id: request for request in requests}
    if len(expected) != len(requests):
        raise ValueError("Repeated report identifier in batch")
    output = Path(output)
    previous = read_results(output) if resume and output.exists() else []
    results = {}
    for result in previous:
        identifier = result.input.report_id
        if identifier not in expected or identifier in results:
            raise ValueError("Unexpected or repeated report in saved batch")
        validate_saved(result, expected[identifier], engine.provenance)
        results[identifier] = result
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("a" if resume else "x", encoding="utf-8", newline="\n") as stream:
        for request in requests:
            if request.report_id in results:
                continue
            result = engine.run(request)
            stream.write(json.dumps(result.model_dump(mode="json"), ensure_ascii=False, allow_nan=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
            results[request.report_id] = result
            print(f"{len(results)}/{len(requests)} {request.report_id}: {result.status}", file=sys.stderr, flush=True)
    return [results[request.report_id] for request in requests]
