import argparse
import hashlib
import json
import platform
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path

from hazard_ops.finops import Budget, BudgetedInference, InferenceCache, OperationsEngine, RateCard
from hazard_ops.single_call import SingleCallEngine
from hazard_worker.batch import read_results, run_batch
from hazard_worker.benchmark import load_baseline, validate_results
from hazard_worker.contracts import AnalysisInput
from hazard_worker.corpus import document_reference, load_benchmark
from hazard_worker.graph import AnalysisEngine, GRAPH_VERSION, GraphConfig
from hazard_worker.inference import GenerationConfig, OllamaInference, PROMPT_SHA256
from hazard_worker.provider import OllamaTransport
from hazard_worker.retrieval import LocalVectorIndex
from hazard_worker.settings import create_embedder, describe_pin, load_settings


ROOT = Path(__file__).resolve().parents[3]
MANIFEST = ROOT / 'evaluation/datasets/asrs-maintenance-v1.json'
DEFAULT = ROOT / 'apps/ai-worker/.runtime/phase3-local-v1'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, content):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(json.dumps(content, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def now():
    return datetime.now(timezone.utc).isoformat()


def prepare(directory):
    corpus = load_benchmark(MANIFEST)
    baseline_path = ROOT / 'evaluation/experiments/asrs-maintenance-baseline-v1.json'
    load_baseline(corpus, baseline_path)
    historical = ROOT / 'apps/ai-worker/.runtime/calibration-functional-v3.jsonl'
    if len(validate_results(corpus, read_results(historical))) != 418:
        raise ValueError('Historical cohort is incomplete')
    directory.mkdir(parents=True, exist_ok=False)
    protected = [*sorted((ROOT / 'apps/ai-worker/hazard_worker').glob('*.py')),
                 *sorted((ROOT / 'evaluation/hazard_eval').glob('*.py')),
                 *sorted((ROOT / 'docs/phase-1').glob('*.md')),
                 *sorted((ROOT / 'docs/phase-2').glob('*.md')),
                 *sorted((ROOT / 'evaluation/experiments').glob('*.json')),
                 MANIFEST, historical,
                 ROOT / 'apps/ai-worker/.runtime/calibration-narrative-only-v2.jsonl',
                 ROOT / 'apps/ai-worker/.runtime/calibration-qwen06b.jsonl',
                 *sorted((ROOT / 'apps/ai-worker/.runtime/index-v1').glob('*'))]
    sources = [Path(__file__), ROOT / 'apps/ai-worker/hazard_ops/finops.py',
               ROOT / 'apps/ai-worker/hazard_ops/single_call.py',
               ROOT / 'docs/phase-3/experiment-local-v1.md']
    for source, target in ((baseline_path, 'baseline.json'), (historical, 'preserved-v3.jsonl'),
                           (ROOT / 'apps/ai-worker/examples/ollama-functional-v3.observed.json', 'config.json')):
        shutil.copyfile(source, directory / target)
    requests = [AnalysisInput(**document_reference(doc), narrative=doc.narrative) for doc in corpus.calibration]
    write(directory / 'requests.json', [request.model_dump(mode='json') for request in requests])
    write(directory / 'labels.json', {key: ref['target'] for key, ref in corpus.references.items()})
    protocol = {'schema_version': 'phase3-local.v1', 'registered_at': now(),
                'python': platform.python_version(), 'platform': platform.platform(),
                'cohort': [document_reference(doc) for doc in corpus.calibration],
                'classes': corpus.classes, 'test_evaluated': False,
                'protected': {str(path.relative_to(ROOT)): digest(path) for path in protected if path.is_file()},
                'sources': {str(path.relative_to(ROOT)): digest(path) for path in sources},
                'inputs': {path.name: digest(path) for path in directory.iterdir() if path.is_file()},
                'prices': RateCard('USD', 'ollama-loopback-api-20261227.v1', '0', '0').metadata(),
                'budget': {'currency': 'USD', 'limit': '0', 'per_call_cap': '0',
                           'scope': 'Local API only; hardware and energy unmeasured'},
                'cache': {'initial': 'empty', 'max_entries': 1024, 'scope': 'per process'},
                'measurement': 'Operation boundaries; no reconstructed usage or historical wall time'}
    write(directory / 'protocol.json', protocol)
    print(json.dumps({'registered': str(directory), 'expected': len(requests), 'protected': len(protocol['protected'])}))


def protocol_file(root, name, section):
    if section == 'sources' and Path(name).as_posix() == 'apps/ai-worker/scripts/phase3_local.py':
        # The original path is part of the frozen protocol. Validate its exact source snapshot.
        return root / 'docs/phase-3/local-experiment-source.v1.py.txt'
    return root / name


def verify(directory):
    protocol = read(directory / 'protocol.json')
    for section in ('protected', 'sources'):
        for name, expected in protocol[section].items():
            if digest(protocol_file(ROOT, name, section)) != expected:
                raise ValueError(f'Frozen file changed: {name}')
    for name, expected in protocol['inputs'].items():
        if digest(directory / name) != expected:
            raise ValueError(f'Input changed: {name}')
    return protocol


def run(directory, arm, resume):
    verify(directory)
    settings = load_settings(directory / 'config.json')
    transport = OllamaTransport(settings.base_url, settings.timeout_seconds)
    client = OllamaInference(transport, describe_pin(transport, settings.inference), GenerationConfig(**settings.generation))
    budget = None
    if arm == 'single':
        engine = SingleCallEngine(client)
    else:
        corpus = load_benchmark(MANIFEST)
        index = LocalVectorIndex.load(ROOT / 'apps/ai-worker/.runtime/index-v1', create_embedder(settings), corpus.metadata)
        budget = Budget('0', 'USD')
        client = BudgetedInference(client, budget, RateCard('USD', 'ollama-loopback-api-20261227.v1', '0', '0'), '0',
                                   {'graph_version': GRAPH_VERSION, 'prompt_sha256': PROMPT_SHA256,
                                    'index_version': index.metadata['index_sha256']}, cache=InferenceCache())
        engine = OperationsEngine(AnalysisEngine(client, index, GraphConfig(**settings.graph)))
    requests = [AnalysisInput.model_validate(row) for row in read(directory / 'requests.json')]
    segment = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
    write(directory / f'{arm}-{segment}-start.json', {'started_at': now(), 'resume': resume,
          'provenance': engine.provenance, 'protocol_sha256': digest(directory / 'protocol.json'), 'initial_cache': 'empty'})
    started = time.perf_counter()
    results = run_batch(engine, requests, directory / f'{arm}.jsonl', resume=resume)
    write(directory / f'{arm}-{segment}-end.json', {'finished_at': now(), 'results': len(results),
          'elapsed_seconds': time.perf_counter() - started,
          'budget': budget.cost_per_accepted(0, 'Specialist review required; completed is not acceptance') if budget else None,
          'results_sha256': digest(directory / f'{arm}.jsonl')})
    verify(directory)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['prepare', 'run', 'verify'])
    parser.add_argument('--directory', type=Path, default=DEFAULT)
    parser.add_argument('--arm', choices=['single', 'budget'], default='budget')
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare(args.directory)
    elif args.action == 'run':
        run(args.directory, args.arm, args.resume)
    else:
        protocol = verify(args.directory)
        print(json.dumps({'preserved': len(protocol['protected']), 'sources': len(protocol['sources'])}))


if __name__ == '__main__':
    main()
