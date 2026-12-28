import pytest

from hazard_ops.evaluation import prepare_reviews
from hazard_worker.contracts import make_input
from test_ops_evaluation import completed_result, rating


def scored_forms(count=12):
    requests = [make_input(str(index), f'group-{index}', 'v1', 'Panel was loose.') for index in range(count)]
    results = [completed_result(request) for request in requests]
    for result in results:
        result.retrieval['cases'] = [{'report_id': 'neighbor', 'group_id': 'neighbor-group'}]
    forms = prepare_reviews(requests, results)
    reference = [rating(form, dimension, index % 3, 'reference-ai.v1')
                 for index, form in enumerate(forms) for dimension in form['dimensions']]
    judge = [rating(form, dimension, index % 3, 'judge-ai.v1')
             for index, form in enumerate(forms) for dimension in form['dimensions']]
    return forms, reference, judge


def test_perfect_ai_agreement_never_becomes_human_validation():
    from hazard_ops.ai_review import assess_ai_agreement

    forms, reference, judge = scored_forms()
    report = assess_ai_agreement(forms, reference, judge)
    assert report['reference_kind'] == 'ai'
    assert report['human_judgments_observed'] == 0
    assert report['human_validation_status'] == 'not_established'
    assert report['ai_agreement_criteria_met'] is True
    assert report['dimensions']['support']['cohen_kappa'] == 1
    assert report['dimensions']['support']['assessable_pair_coverage'] == 1
    assert 'human_version' not in report



def test_ai_reference_cannot_score_fidelity_without_a_published_analysis():
    from hazard_ops.ai_review import assess_ai_agreement

    forms, _, _ = scored_forms(1)
    forms[0]['analysis'].update(status='review_required', published=None, review_reasons=['ambiguous'])
    reference = [rating(forms[0], 'fidelity', 2, 'reference-ai.v1')]
    judge = [rating(forms[0], 'fidelity', 'not_assessable', 'judge-ai.v1')]
    with pytest.raises(ValueError, match='unavailable'):
        assess_ai_agreement(forms, reference, judge)


def test_missing_judge_scores_stay_in_assessable_coverage_denominator():
    from hazard_ops.ai_review import assess_ai_agreement

    forms, reference, judge = scored_forms()
    report = assess_ai_agreement(forms, reference, judge[:32])
    assert report['missing_judge'] == 16
    assert report['dimensions']['support']['numeric_pairs'] == 8
    assert report['dimensions']['support']['expected_assessable'] == 12
    assert report['dimensions']['support']['assessable_pair_coverage'] == 8 / 12
    assert report['ai_agreement_criteria_met'] is False


def test_constant_matching_ai_scores_do_not_establish_a_defined_kappa():
    from hazard_ops.ai_review import assess_ai_agreement

    forms, reference, judge = scored_forms()
    for record in [*reference, *judge]:
        record['rating'] = 2
    report = assess_ai_agreement(forms, reference, judge)
    assert report['dimensions']['support']['exact_agreement'] == 1
    assert report['dimensions']['support']['cohen_kappa'] is None
    assert report['ai_agreement_criteria_met'] is False
