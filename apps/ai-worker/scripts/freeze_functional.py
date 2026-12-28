import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from hazard_worker.cli import reproducibility
from hazard_worker.corpus import load_benchmark
from hazard_worker.graph import GRAPH_VERSION
from hazard_worker.inference import PROMPT_SHA256, PROMPT_VERSION
from hazard_worker.settings import load_settings


parser = argparse.ArgumentParser()
parser.add_argument("--config", type=Path, required=True)
parser.add_argument("--results", type=Path, required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parents[3]
assert not args.results.exists(), "Protocol must precede the new comparison file"
corpus = load_benchmark(root / "evaluation/datasets/asrs-maintenance-v1.json")
settings = load_settings(args.config)
environment = reproducibility()
protocol_path = root / "docs/phase-2/experiment-functional-v3.md"
sources = environment["source_sha256"]
for path in [protocol_path, args.config, *Path(__file__).parent.glob("*.py")]:
    sources[path.resolve().relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
snapshot = root / "apps/ai-worker/.runtime/functional-v3-source"
snapshot.mkdir(exist_ok=False)
for name in sources:
    destination = snapshot / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes((root / name).read_bytes())
index = json.loads((root / "apps/ai-worker/.runtime/index-v1/index.json").read_text(encoding="utf-8"))["metadata"]
report = {"experiment": "asrs-maintenance-engine-functional-v3",
    "registered_at_utc": datetime.now(timezone.utc).isoformat(),
    "purpose": "Descriptive research closure; observed calibration is not an independent final evaluation",
    "results_file": args.results.resolve().relative_to(root).as_posix(),
    "graph_version": GRAPH_VERSION, "prompt_version": PROMPT_VERSION, "prompt_sha256": PROMPT_SHA256,
    "configuration": settings.model_dump(mode="json"), "index_sha256": index["index_sha256"],
    "expected_calibration_ids": [document.report_id for document in corpus.calibration],
    "preselected_calibration_examples": [document.report_id for document in corpus.calibration[:3]],
    "primary_metric": "Macro F1 across seven fixed classes; all 418 cases, abstentions count as errors",
    "functional_criteria": ["Real published classification and reported factors with exact evidence",
        "Report every preselected example irrespective of outcome", "All 418 states included",
        "Literal validators, legitimate abstention and final-test isolation preserved",
        "Independent review and phase-1 regression pass"],
    "baseline_sha256": hashlib.sha256((root / "evaluation/experiments/asrs-maintenance-baseline-v1.json").read_bytes()).hexdigest(),
    "reproducibility": environment}
output = root / "evaluation/experiments/asrs-maintenance-engine-functional-v3-protocol.json"
with output.open("x", encoding="utf-8", newline="\n") as stream:
    stream.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"registered": output.as_posix(), "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
                  "model": settings.inference.model, "prompt_sha256": PROMPT_SHA256,
                  "expected": len(corpus.calibration)}, indent=2))
