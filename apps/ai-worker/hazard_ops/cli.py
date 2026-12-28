import argparse
import hashlib
import json
import sys
from pathlib import Path


def reject_duplicate_keys(pairs):
    content = {}
    for name, entry in pairs:
        if name in content:
            raise ValueError("Duplicate JSON property")
        content[name] = entry
    return content


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=reject_duplicate_keys)


def read_records(path):
    path = Path(path)
    if path.suffix == ".jsonl":
        return [json.loads(line, object_pairs_hook=reject_duplicate_keys)
                for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    records = read_json(path)
    if not isinstance(records, list):
        raise ValueError("Expected a JSON array or JSONL records")
    return records


def write_json(path, content):
    path = Path(path)
    encoded = json.dumps(content, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(encoded)


def source_hashes():
    package = Path(__file__).resolve().parent
    return {f"{directory.name}/{path.name}": hashlib.sha256(path.read_bytes()).hexdigest()
            for directory in (package, package.parent / "hazard_worker")
            for path in sorted(directory.glob("*.py"))}


def make_parser():
    parser = argparse.ArgumentParser(description="Hazard: avaliações e operações locais independentes")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, flags in {
        "telemetry": ("results",),
        "evaluate": ("requests", "results", "labels"),
        "review-template": ("requests", "results"),
        "agreement": ("forms", "human", "judge"),
        "judge-template": ("forms",),
        "compare": ("runs",),
        "factor-score": ("predictions", "references"),
        "retrieval-score": ("rankings", "relevance"),
        "cost": ("telemetry", "prices"),
        "demo": (),
    }.items():
        command = commands.add_parser(name)
        for flag in flags:
            command.add_argument(f"--{flag}", type=Path, required=True)
        command.add_argument("--output", type=Path, required=True)
        if name == "retrieval-score":
            command.add_argument("--k", type=int, required=True)
            command.add_argument("--exclusions", type=Path)
    return parser


def execute(args):
    from hazard_ops.comparison import compare
    from hazard_ops.evaluation import (
        evaluate, evaluate_agreement, prepare_reviews, score_factor_sets, score_retrieval,
    )
    from hazard_ops.telemetry import summarize

    if args.command == "demo":
        from hazard_ops.demo import run_demo

        run_demo(args.output)
        return
    if args.command == "telemetry":
        report = summarize(read_records(args.results))
    elif args.command == "evaluate":
        report = evaluate(read_records(args.requests), read_records(args.results), read_json(args.labels))
    elif args.command == "review-template":
        report = prepare_reviews(read_records(args.requests), read_records(args.results))
    elif args.command == "agreement":
        report = evaluate_agreement(read_records(args.forms), read_records(args.human), read_records(args.judge))
    elif args.command == "judge-template":
        from hazard_ops.judge import prepare_judge_tasks

        report = prepare_judge_tasks(read_records(args.forms))
    elif args.command == "compare":
        report = compare(read_records(args.runs))
    elif args.command == "factor-score":
        report = score_factor_sets(read_json(args.predictions), read_json(args.references))
    elif args.command == "cost":
        from hazard_ops.costing import estimate_cost
        from hazard_ops.finops import RateCard

        report = estimate_cost(read_json(args.telemetry), RateCard(**read_json(args.prices)))
    else:
        report = score_retrieval(read_json(args.rankings), read_json(args.relevance), args.k,
                                 read_json(args.exclusions) if args.exclusions else None)
    if isinstance(report, dict):
        sources = {name: hashlib.sha256(path.read_bytes()).hexdigest()
                   for name, path in vars(args).items() if isinstance(path, Path) and name != "output"}
        report["input_files_sha256"] = sources
        report["source_files_sha256"] = source_hashes()
    write_json(args.output, report)


def main(argv=None):
    args = make_parser().parse_args(argv)
    try:
        execute(args)
    except (ValueError, TypeError, KeyError, OSError) as error:
        print(f"Operation failed ({type(error).__name__}); verify inputs and use a new output path.", file=sys.stderr)
        return 1
    return 0
