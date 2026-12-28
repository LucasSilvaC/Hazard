import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from hazard_ops.cli import reject_duplicate_keys
from hazard_ops.evaluation import REVIEW_DIMENSIONS, evaluate_agreement, fingerprint, validated_ratings
from hazard_ops.finops import RateCard
from hazard_ops.judge_runner import prepare_local_tasks
from hazard_ops.telemetry import token_usage


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=reject_duplicate_keys)


def registered_tasks(package, judge, manifest):
    neighbors = read(package / 'neighbors-private.json')
    forms, expected, hashes = {}, {}, {}
    for partition, count in (('adjustment', 18), ('confirmation', 36)):
        forms[partition] = read(package / f'{partition}-forms-private.json')
        if len(forms[partition]) != count or manifest['counts'][partition] != count:
            raise ValueError('Frozen review partition count differs')
        regenerated = prepare_local_tasks(forms[partition], neighbors)
        path = judge / f'{partition}-tasks.json'
        if read(path) != regenerated:
            raise ValueError('Judge tasks differ from the frozen review package')
        for form in forms[partition]:
            if manifest['analysis_bindings'][form['review_id']] != fingerprint(form['analysis']):
                raise ValueError('Frozen analysis binding differs')
        expected.update({(partition, task['review_id']): task for task in regenerated})
        hashes[path.name] = digest(path)
    return forms, expected, hashes


def validate_response(row, task, rater_version):
    if row.get('task_sha256') != task['task_sha256']:
        raise ValueError('Unbound judge response task')
    ratings = row.get('ratings')
    if not isinstance(ratings, list):
        raise ValueError('Judge ratings must be a list')
    if 'error' in row:
        if ratings or not isinstance(row['error'], str) or not row['error'].strip():
            raise ValueError('A failed judge attempt cannot contain ratings')
        return
    indexed, version = validated_ratings(ratings, {row['review_id']: task})
    if len(indexed) != len(REVIEW_DIMENSIONS) or version != rater_version:
        raise ValueError('Successful judge ratings must cover all four dimensions and configuration')
    if any(indexed[(row['review_id'], dimension)] != 'not_assessable'
           for dimension in task['required_not_assessable']):
        raise ValueError('Judge ratings assess unavailable material')


def report(directory, output):
    package, judge = directory / 'review-package', directory / 'judge-local-v1'
    manifest = read(package / 'manifest.json')
    for name, expected in manifest['files'].items():
        path = (package / name).resolve()
        if path.parent != package.resolve() or digest(path) != expected:
            raise ValueError('Frozen specialist package changed')
    encoded = (judge / 'responses.jsonl').read_bytes()
    prefix = encoded[:encoded.rfind(b'\n') + 1]
    rows = [json.loads(line, object_pairs_hook=reject_duplicate_keys)
            for line in prefix.decode('utf-8').splitlines() if line.strip()]
    protocol = read(judge / 'protocol.json')
    if protocol['review_manifest_sha256'] != digest(package / 'manifest.json'):
        raise ValueError('Judge belongs to another review package')
    if protocol.get('schema_version') != 'phase3-judge-local.v1' or protocol.get('max_calls') != 54:
        raise ValueError('Judge protocol or maximum calls differ')
    root = Path(__file__).resolve().parents[3]
    for name, expected in protocol['sources'].items():
        path = (root / name).resolve()
        if not path.is_relative_to(root) or digest(path) != expected:
            raise ValueError('Registered judge source changed')
    forms, expected_tasks, task_hashes = registered_tasks(package, judge, manifest)
    expected_identities = set(expected_tasks)
    prices = RateCard('USD', 'ollama-loopback-api-20261227.v1', '0', '0')
    tokens, errors = Counter(), Counter()
    unknown, known = 0, prices.cost({'input_tokens': 0, 'output_tokens': 0})
    seen = set()
    for row in rows:
        identity = (row['partition'], row['review_id'])
        if identity not in expected_identities:
            raise ValueError('Unknown judge response identity or partition')
        if identity in seen:
            raise ValueError('Duplicate judge attempt without a registered retry')
        seen.add(identity)
        validate_response(row, expected_tasks[identity], protocol['rater_version'])
        usage = token_usage(row.get('usage', {}))
        tokens.update({key: value for key, value in usage.items() if value is not None})
        cost = prices.cost(usage)
        unknown += cost is None
        if cost is not None:
            known += cost
        if 'error' in row:
            errors[row['error']] += 1
    agreements = {}
    for partition in ('adjustment', 'confirmation'):
        ratings = []
        for row in rows:
            if row['partition'] != partition:
                continue
            ratings.extend(row['ratings'])
        agreements[partition] = evaluate_agreement(forms[partition], [], ratings)
    result = {'schema_version': 'phase3-judge-report.v1', 'expected_attempts': 54,
              'submitted_attempts': len(rows), 'status': 'complete' if seen == expected_identities else 'partial',
              'successful_attempts': len(rows) - sum(errors.values()), 'errors': dict(errors),
              'usage': dict(tokens), 'unknown_usage_attempts': unknown,
              'known_api_subtotal_usd': str(known),
              'observed_api_total_estimate_usd': str(known) if rows and not unknown else None,
              'hardware_energy': None, 'latency_scope': 'Calls sharing server with inference arms; contention included',
              'cost_scope': 'Observed judge calls only; includes failed calls with returned usage, excludes inference/embeddings/hardware',
              'human_judgments_observed': 0, 'accepted_count_observed': 0,
              'cost_per_accepted': None, 'calibration_status': 'not_established',
              'agreements': agreements,
              'response_prefix_bytes': len(prefix), 'response_prefix_sha256': hashlib.sha256(prefix).hexdigest(),
              'protocol_sha256': digest(judge / 'protocol.json'),
              'task_files_sha256': task_hashes,
              'source_sha256': digest(Path(__file__))}
    with output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps({key: result[key] for key in ('status', 'submitted_attempts', 'errors', 'calibration_status')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report(args.directory, args.output)
