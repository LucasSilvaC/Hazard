import argparse
import hashlib
import json
from pathlib import Path

from hazard_ops.ai_review import PILOT_CRITERIA, assess_ai_agreement
from hazard_ops.cli import reject_duplicate_keys
from hazard_ops.evaluation import validated_ratings
from scripts.report_judge_results import report as judge_report
from scripts.run_local_experiment import verify


ROOT = Path(__file__).resolve().parents[3]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=reject_duplicate_keys)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, content):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(content, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def reference_seal(reference):
    manifest = read(reference / 'manifest.json')
    files = manifest.get('output_files_sha256', manifest.get('outputs_sha256'))
    required = {'protocol.json', 'adjustment-ai-ratings.json', 'confirmation-ai-ratings.json'}
    if not isinstance(files, dict) or not required.issubset(files):
        raise ValueError('AI reference must seal its protocol and both rating files')
    for name, expected in files.items():
        path = (reference / name).resolve()
        if not path.is_relative_to(reference.resolve()) or digest(path) != expected:
            raise ValueError('AI reference seal differs')
    for name, expected in manifest['input_files_sha256'].items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or digest(path) != expected:
            raise ValueError('AI reference input manifest differs')
    public = (ROOT / manifest['public_report']).resolve()
    if not public.is_relative_to(ROOT) or digest(public) != manifest['public_report_sha256']:
        raise ValueError('AI reference public report differs')
    protocol = read(reference / 'protocol.json')
    if (protocol.get('schema_version') != 'phase3-ai-specialist-protocol.v1'
            or protocol.get('rater_version') != 'scientific-ai-specialist.v1'
            or manifest.get('rater_version') != protocol['rater_version']
            or manifest.get('human_judgments') != 0):
        raise ValueError('Unexpected AI reference version')
    for name, expected in protocol['inputs_sha256'].items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or digest(path) != expected:
            raise ValueError('AI reference belongs to different input material')
    return protocol


def compare(directory, reference, output):
    if output.exists():
        raise ValueError('AI agreement output must be new')
    verify(directory)
    approval = read(directory / 'criteria-approved.json')
    if approval.get('approved') is not True or approval.get('calibration') != PILOT_CRITERIA:
        raise ValueError('AI comparison must retain the explicitly approved pilot criteria')
    reference_protocol = reference_seal(reference)
    forms, references, ratings = {}, {}, {}
    judge = directory / 'judge-local-v1'
    inputs = {}
    for partition, count in (('adjustment', 18), ('confirmation', 36)):
        form_path = directory / 'review-package' / f'{partition}-forms-private.json'
        reference_path = reference / f'{partition}-ai-ratings.json'
        judge_path = judge / f'{partition}-judge-ratings.json'
        forms[partition], references[partition], ratings[partition] = read(form_path), read(reference_path), read(judge_path)
        expected = {form['review_id']: form for form in forms[partition]}
        indexed, version = validated_ratings(references[partition], expected)
        if len(expected) != count or len(indexed) != count * 4 or version != reference_protocol['rater_version']:
            raise ValueError('AI reference must cover all registered forms and four dimensions')
        for path in (form_path, reference_path, judge_path):
            inputs[str(path.resolve().relative_to(ROOT))] = digest(path)
    comparisons = {partition: assess_ai_agreement(forms[partition], references[partition], ratings[partition])
                   for partition in forms}
    output.mkdir(parents=True, exist_ok=False)
    judge_report(directory, output / 'judge-input-validation.json')
    validated_judge = read(output / 'judge-input-validation.json')
    if validated_judge['status'] != 'complete':
        raise ValueError('Local judge attempts are still incomplete')
    raw = [json.loads(line, object_pairs_hook=reject_duplicate_keys)
           for line in (judge / 'responses.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    for partition in forms:
        observed = [rating for row in raw if row['partition'] == partition for rating in row['ratings']]
        if observed != ratings[partition]:
            raise ValueError('Judge rating export differs from the validated raw attempts')
    disagreements = []
    for partition in comparisons:
        reference_index, _ = validated_ratings(references[partition], {form['review_id']: form for form in forms[partition]})
        for record in ratings[partition]:
            key = (record['review_id'], record['dimension'])
            if reference_index[key] != record['rating']:
                disagreements.append({'partition': partition, 'review_id': key[0], 'dimension': key[1],
                                      'reference_ai_rating': reference_index[key], 'judge_rating': record['rating']})
        write(output / f'{partition}-ai-agreement.json', comparisons[partition])
    inputs['ai-reference-manifest.json'] = digest(reference / 'manifest.json')
    inputs['ai-reference-protocol.json'] = digest(reference / 'protocol.json')
    inputs['judge-protocol.json'] = digest(judge / 'protocol.json')
    inputs['judge-responses.jsonl'] = digest(judge / 'responses.jsonl')
    summary = {'schema_version': 'phase3-learning-ai-review.v1', 'reference_kind': 'ai',
               'review_status': 'delivered', 'human_judgments_observed': 0,
               'human_validation_status': 'not_established', 'judge_used_for_version_selection': False,
               'confirmation_ai_criteria_met': comparisons['confirmation']['ai_agreement_criteria_met'],
               'criteria': PILOT_CRITERIA, 'input_files_sha256': inputs,
               'judge_errors': validated_judge['errors'], 'disagreements': len(disagreements),
               'reference_reading_scope': reference_protocol.get('reading_scope'),
               'source_files_sha256': {str(path.relative_to(ROOT)): digest(path) for path in (
                   Path(__file__), ROOT / 'apps/ai-worker/hazard_ops/ai_review.py')},
               'limitations': 'Educational AI review, not human reference or independent evidence of truth. Observed errors and undefined kappa remain visible.'}
    write(output / 'summary.json', summary)
    write(output / 'disagreements.json', disagreements)
    lines = ['# Concordância IA–IA — validação didática', '',
             'Referência: scientific-ai-specialist.v1. Julgamentos humanos: zero. '
             'Esta comparação não estabelece calibração humana ou precisão absoluta.', '',
             '| Partição | Dimensão | Pares / avaliáveis | Cobertura | Exata | Kappa | Critério IA |',
             '| --- | --- | ---: | ---: | ---: | ---: | --- |']
    for partition, comparison in comparisons.items():
        for dimension, score in comparison['dimensions'].items():
            values = ['indefinido' if score[key] is None else f'{score[key]:.4f}'
                      for key in ('assessable_pair_coverage', 'exact_agreement', 'cohen_kappa')]
            lines.append(f"| {partition} | {dimension} | {score['numeric_pairs']}/{score['expected_assessable']} | "
                         + ' | '.join(values) + f" | {'atendido' if score['ai_criteria_met'] else 'não demonstrado'} |")
    lines += ['', f"Critérios na confirmação: {'atendidos' if summary['confirmation_ai_criteria_met'] else 'não demonstrados'}.",
              f"Erros do juiz preservados: {json.dumps(summary['judge_errors'])}. Divergências: {len(disagreements)}.",
              'Matrizes por dimensão e hashes estão nos JSONs locais. Ajuste é diagnóstico; confirmação não foi usada para retreinar o juiz.',
              '', 'Escopo de leitura do revisor IA: ' + str(summary['reference_reading_scope']), '']
    with (output / 'report.md').open('x', encoding='utf-8', newline='\n') as stream:
        stream.write('\n'.join(lines))
    write(output / 'manifest.json', {'schema_version': 'phase3-ai-comparison-manifest.v1',
          'output_files_sha256': {path.name: digest(path) for path in sorted(output.iterdir()) if path.is_file()},
          'input_files_sha256': inputs})
    print(json.dumps({'review_status': 'delivered', 'confirmation_ai_criteria_met': summary['confirmation_ai_criteria_met']}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    compare(args.directory, args.reference, args.output)
