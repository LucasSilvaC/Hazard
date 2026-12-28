import argparse
import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from hazard_ops.evaluation import prepare_reviews
from hazard_ops.telemetry import fingerprint
from hazard_worker.batch import read_results
from hazard_worker.corpus import document_reference, load_benchmark


ROOT = Path(__file__).resolve().parents[3]


def rank(reference):
    return fingerprint({'salt': 'phase3-review.v1', 'group': reference['group_id'], 'id': reference['report_id']})


def write(directory, name, content):
    with (directory / name).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(content, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def prepare(source, output):
    corpus = load_benchmark(ROOT / 'evaluation/datasets/asrs-maintenance-v1.json')
    requests = json.loads((source / 'requests.json').read_text(encoding='utf-8'))
    forms = prepare_reviews(requests, [row.model_dump(mode='json') for row in read_results(source / 'preserved-v3.jsonl')])
    completed = sorted([form for form in forms if form['analysis']['status'] == 'completed'], key=lambda form: rank(form['reference']))
    reviews = sorted([form for form in forms if form['analysis']['status'] == 'review_required'], key=lambda form: rank(form['reference']))[:36]
    if len(completed) != 18 or len(reviews) != 36:
        raise ValueError('The registered sampling strata changed')
    partitions = {'adjustment': completed[:6] + reviews[:12], 'confirmation': completed[6:] + reviews[12:]}
    groups = [{form['reference']['group_id'] for form in selected} for selected in partitions.values()]
    if groups[0] & groups[1]:
        raise ValueError('Review partitions share groups; do not silently resample')
    development = {doc.report_id: doc for doc in corpus.development}
    neighbors, blinded, annotations = {}, {}, []
    for partition, selected in partitions.items():
        blinded[partition] = []
        for form in selected:
            reference = form['reference']
            identifier = reference['report_id']
            cases = []
            for neighbor in form['analysis']['retrieval']['cases']:
                doc = development[neighbor['report_id']]
                if any(neighbor[key] != value for key, value in document_reference(doc).items()):
                    raise ValueError('Retrieved identity mismatch')
                if doc.group_id == reference['group_id'] or doc.narrative_sha256 == reference['narrative_sha256']:
                    raise ValueError('Excluded neighbor in review supplement')
                cases.append(asdict(doc))
            neighbors[identifier] = cases
            published = form['analysis']['published']
            if published:
                published = {key: published[key] for key in ('classification', 'factors', 'disposition', 'uncertainty_reasons')}
            blinded[partition].append({'review_id': form['review_id'], 'narrative': form['narrative'],
                'published': published, 'status': form['analysis']['status'],
                'review_reasons': form['analysis']['review_reasons'],
                'retrieved_narratives': [case['narrative'] for case in cases],
                'dimensions': form['dimensions'], 'rating_scale': form['rating_scale'],
                'ratings': dict.fromkeys(form['dimensions']), 'reviewer_id': None, 'justification': None})
            eligible = [doc for doc in corpus.development if doc.report_id != identifier
                        and doc.group_id != reference['group_id'] and doc.narrative_sha256 != reference['narrative_sha256']]
            pool = sorted(eligible, key=lambda doc: fingerprint({'salt': 'phase3-relevance.v1',
                                'query': identifier, 'candidate': doc.report_id}))[:20]
            annotations.append({'review_id': form['review_id'], 'report_id': identifier, 'partition': partition,
                'reference_factors': None, 'emitted_factor_concept_mapping': None,
                'relevance_pool_ids': [doc.report_id for doc in pool], 'relevant_ids': None,
                'annotation_status': 'pending', 'annotator_version': None})
    output.mkdir(parents=True, exist_ok=False)
    for partition, selected in partitions.items():
        write(output, f'{partition}-forms-private.json', selected)
        write(output, f'{partition}-human-blinded.json', blinded[partition])
        write(output, f'{partition}-human-ratings.json', [])
    write(output, 'neighbors-private.json', neighbors)
    write(output, 'annotations-template.json', annotations)
    pool_ids = {identifier for row in annotations for identifier in row['relevance_pool_ids']}
    write(output, 'relevance-pool-private.json', [asdict(development[identifier]) for identifier in sorted(pool_ids)])
    manifest = {'schema_version': 'phase3-review-package.v2', 'rubric_version': 'hazard-review.v1',
                'sampling': '18 completed and 36 hash-selected review_required; enriched, not population acceptance',
                'counts': {key: len(value) for key, value in partitions.items()},
                'relevance_scope': '20 hash-selected eligible development candidates/query, independent of retrieval ranking',
                'protocol_sha256': hashlib.sha256((source / 'protocol.json').read_bytes()).hexdigest(),
                'source_results_sha256': hashlib.sha256((source / 'preserved-v3.jsonl').read_bytes()).hexdigest(),
                'files': {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in output.iterdir()},
                'analysis_bindings': {form['review_id']: fingerprint(form['analysis']) for selected in partitions.values() for form in selected},
                'human_ratings_observed': 0, 'accepted_analyses_observed': 0, 'calibration_status': 'not_established'}
    write(output, 'manifest.json', manifest)
    print(json.dumps({'prepared': str(output), 'counts': manifest['counts'], 'annotation_queries': len(annotations)}))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    prepare(args.directory, args.output)


if __name__ == '__main__':
    main()
