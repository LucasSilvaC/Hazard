import argparse
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from hazard_ops.evaluation import evaluate_agreement
from hazard_ops.judge_runner import LocalJudge, prepare_local_tasks
from hazard_worker.provider import OllamaTransport, ProviderError
from hazard_worker.settings import describe_pin, load_settings


ROOT = Path(__file__).resolve().parents[3]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, content):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(content, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def run(directory, output):
    package = directory / 'review-package'
    manifest = read(package / 'manifest.json')
    for name, expected in manifest['files'].items():
        if digest(package / name) != expected:
            raise ValueError('Frozen review package changed')
    forms = {part: read(package / f'{part}-forms-private.json') for part in ('adjustment', 'confirmation')}
    neighbors = read(package / 'neighbors-private.json')
    tasks = {part: prepare_local_tasks(selected, neighbors) for part, selected in forms.items()}
    settings = load_settings(directory / 'config.json')
    transport = OllamaTransport(settings.base_url, settings.timeout_seconds)
    judge = LocalJudge(transport, describe_pin(transport, settings.inference), settings.generation)
    output.mkdir(parents=True, exist_ok=False)
    write(output / 'protocol.json', {'schema_version': 'phase3-judge-local.v1',
          'registered_at': datetime.now(timezone.utc).isoformat(), 'rater_version': judge.rater_version,
          'configuration': judge.metadata, 'human_judgments_available': False,
          'review_manifest_sha256': digest(package / 'manifest.json'),
          'sources': {str(path.relative_to(ROOT)): digest(path) for path in (
              Path(__file__), ROOT / 'apps/ai-worker/hazard_ops/judge_runner.py',
              ROOT / 'apps/ai-worker/hazard_ops/evaluation.py')},
          'threshold_status': 'proposal; cannot authorize selection without explicit decision and human confirmation',
          'parallelism': 'Shares local model server with benchmark; observed latency includes contention',
          'api_prices_usd_per_million': {'input': '0', 'output': '0'},
          'hardware_energy': 'unmeasured', 'max_calls': 54, 'retries': 0})
    for part, entries in tasks.items():
        write(output / f'{part}-tasks.json', entries)
    ratings = {part: [] for part in forms}
    with (output / 'responses.jsonl').open('x', encoding='utf-8', newline='\n') as stream:
        for part, entries in tasks.items():
            for number, task in enumerate(entries, 1):
                started = time.perf_counter()
                try:
                    response = judge.judge(task)
                except ProviderError as error:
                    response = {'error': error.code, 'raw_content': error.raw_content,
                                'usage': error.usage or {}, 'ratings': [],
                                'elapsed_seconds': time.perf_counter() - started,
                                'task_sha256': task['task_sha256']}
                ratings[part].extend(response['ratings'])
                stream.write(json.dumps({'partition': part, 'review_id': task['review_id'], **response}, ensure_ascii=False) + '\n')
                stream.flush()
                os.fsync(stream.fileno())
                print(f'{part} {number}/{len(entries)}: {response.get("error", "rated")}', flush=True)
    for part in forms:
        write(output / f'{part}-judge-ratings.json', ratings[part])
        write(output / f'{part}-agreement.json', evaluate_agreement(forms[part], [], ratings[part]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    run(args.directory, args.output)


if __name__ == '__main__':
    main()
