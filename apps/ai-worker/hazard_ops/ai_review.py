from hazard_ops.evaluation import REVIEW_DIMENSIONS, evaluate_agreement, validated_forms, validated_ratings


PILOT_CRITERIA = {'minimum_numeric_pairs_per_dimension': 10,
                  'minimum_assessable_pair_coverage': 0.8,
                  'minimum_exact_agreement': 0.8, 'minimum_cohen_kappa': 0.6}


def applicable_dimensions(form):
    available = {'uncertainty'}
    if form['analysis']['published'] is not None:
        available.update(('fidelity', 'support'))
    if form['analysis']['retrieval']['cases']:
        available.add('relevance')
    return available


def assess_ai_agreement(forms, reference_ratings, judge_ratings):
    indexed = validated_forms(forms)
    for ratings in (reference_ratings, judge_ratings):
        decisions, _ = validated_ratings(ratings, indexed)
        if any(type(score) is int and dimension not in applicable_dimensions(indexed[identifier])
               for (identifier, dimension), score in decisions.items()):
            raise ValueError('Numeric AI rating for unavailable dimension')
    observed = evaluate_agreement(forms, reference_ratings, judge_ratings)
    dimensions = observed['dimensions']
    for dimension in REVIEW_DIMENSIONS:
        expected = sum(dimension in applicable_dimensions(form) for form in indexed.values())
        score = dimensions[dimension]
        coverage = score['numeric_pairs'] / expected if expected else None
        score.update(expected_assessable=expected, assessable_pair_coverage=coverage,
                     ai_criteria_met=(score['numeric_pairs'] >= 10 and coverage is not None and coverage >= 0.8
                                      and score['exact_agreement'] is not None and score['exact_agreement'] >= 0.8
                                      and score['cohen_kappa'] is not None and score['cohen_kappa'] >= 0.6))
    return {'schema_version': 'phase3-ai-reference-agreement.v1', 'reference_kind': 'ai',
            'reference_ai_version': observed['human_version'], 'judge_version': observed['judge_version'],
            'rubric_version': observed['rubric_version'], 'review_forms': observed['review_forms'],
            'expected_ratings': observed['expected_ratings'], 'numeric_pairs': observed['numeric_pairs'],
            'paired_coverage_all_dimensions': observed['paired_coverage'],
            'submitted_pairs': observed['submitted_pairs'], 'not_assessable_pairs': observed['not_assessable_pairs'],
            'missing_reference_ai': observed['missing_human'], 'missing_judge': observed['missing_judge'],
            'dimensions': dimensions, 'criteria': PILOT_CRITERIA.copy(),
            'ai_agreement_criteria_met': all(score['ai_criteria_met'] for score in dimensions.values()),
            'human_judgments_observed': 0, 'human_validation_status': 'not_established',
            'limitations': 'AI-to-AI agreement for learning only. Agreement is not correctness or human-confirmed calibration.'}
