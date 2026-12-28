import argparse
import hashlib
import importlib.metadata
import json
import platform
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from hazard_worker.batch import read_results, run_batch
from hazard_worker.contracts import export_schemas
from hazard_worker.corpus import build_benchmark_index, load_benchmark
from hazard_worker.retrieval import LocalVectorIndex
from hazard_worker.settings import configure, create_embedder, create_engine, load_settings
from hazard_worker.validation import validate_input


def validate_queries(corpus, requests):
    reserved_ids = set(corpus.metadata["test_report_ids"])
    reserved_groups = set(corpus.metadata["test_group_ids"])
    if any(request.report_id in reserved_ids or request.group_id in reserved_groups for request in requests):
        raise ValueError("The final test is reserved and cannot be queried")
    return requests


def make_parser():
    parser = argparse.ArgumentParser(description="Hazard: motor local de pesquisa, sem consumir teste final")
    commands = parser.add_subparsers(dest="command", required=True)
    schemas = commands.add_parser("schemas", help="Exporta JSON Schemas sem rede")
    schemas.add_argument("--output", type=Path, required=True)
    config = commands.add_parser("configure", help="Fixa digests dos modelos locais já instalados")
    config.add_argument("--base-url", default="http://localhost:11434")
    config.add_argument("--model", required=True)
    config.add_argument("--embedding-model", required=True)
    config.add_argument("--output", type=Path, required=True)
    for name in ("build-index", "analyze", "benchmark", "score"):
        command = commands.add_parser(name)
        command.add_argument("--manifest", type=Path, required=True)
        if name != "score":
            command.add_argument("--config", type=Path, required=True)
            command.add_argument("--index", type=Path, required=True)
        if name in {"analyze", "benchmark"}:
            command.add_argument("--output", type=Path, required=True)
            command.add_argument("--resume", action="store_true")
        if name == "analyze":
            command.add_argument("--input", type=Path, required=True)
        if name == "benchmark":
            command.add_argument("--limit", type=int)
        if name == "score":
            command.add_argument("--results", type=Path, required=True)
            command.add_argument("--baseline", type=Path, required=True)
            command.add_argument("--output", type=Path, required=True)
            command.add_argument("--report", type=Path, required=True)
    return parser


def load_inputs(path):
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".jsonl":
        entries = [json.loads(line) for line in text.splitlines() if line.strip()]
    else:
        parsed = json.loads(text)
        entries = parsed if isinstance(parsed, list) else [parsed]
    if not entries:
        raise ValueError("Input batch is empty")
    return [validate_input(entry) for entry in entries]


def reproducibility():
    package = Path(__file__).resolve().parent
    root = package.parents[2]
    sources = [*sorted(package.glob("*.py")), package.parent / "pyproject.toml",
               package.parent / "requirements.lock.txt", root / "docs/phase-2/plan.md",
               *sorted((root / "contracts/schemas").glob("analysis-*.json"))]
    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=False)
    status = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True, check=False)
    return {"python": platform.python_version(), "platform": platform.platform(),
            "git_revision": revision.stdout.strip(), "git_dirty": bool(status.stdout.strip()),
            "source_sha256": {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                              for path in sources if path.exists()},
            "packages": {name: importlib.metadata.version(name) for name in (
                "langgraph", "langchain-core", "pydantic", "numpy", "scikit-learn")}}


def execute(arguments):
    if arguments.command == "schemas":
        export_schemas(arguments.output)
        return 0
    if arguments.command == "configure":
        configure(arguments.base_url, arguments.model, arguments.embedding_model, arguments.output)
        print(f"Local model digests pinned in {arguments.output}")
        return 0
    corpus = load_benchmark(arguments.manifest)
    if arguments.command == "score":
        from hazard_worker.benchmark import evaluate_results, render_report

        report = evaluate_results(corpus, read_results(arguments.results), arguments.baseline)
        report["reproducibility"].update(reproducibility())
        report["results_sha256"] = hashlib.sha256(arguments.results.read_bytes()).hexdigest()
        outputs = ((arguments.output, json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"),
                   (arguments.report, render_report(report)))
        for path, content in outputs:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
        print(f"Benchmark {report['status']}; final test reserved")
        return 0
    settings = load_settings(arguments.config)
    embedder = create_embedder(settings)
    if arguments.command == "build-index":
        if (arguments.index / "index.json").exists():
            raise ValueError("Index already exists; use a new directory for a new version")
        index = build_benchmark_index(corpus, embedder)
        index.save(arguments.index)
        print(f"Index: {index.metadata['records']} development narratives; {index.metadata['index_sha256']}")
        return 0
    index = LocalVectorIndex.load(arguments.index, embedder, corpus.metadata)
    if arguments.command == "benchmark":
        if arguments.limit is not None and not 1 <= arguments.limit <= len(corpus.calibration):
            raise ValueError("limit must select at least one calibration case")
        requests = [validate_input(asdict(document)) for document in corpus.calibration[:arguments.limit]]
    else:
        requests = load_inputs(arguments.input)
    validate_queries(corpus, requests)
    run_batch(create_engine(settings, index), requests, arguments.output, resume=arguments.resume)
    return 0


def main(argv=None):
    arguments = make_parser().parse_args(argv)
    try:
        return execute(arguments)
    except Exception as error:
        print(f"{type(error).__name__}: {str(error).splitlines()[0]}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
