from app.research.generator import generate_dataset, load_manifest
from app.research.service import RESEARCH_MODES, _evaluate_case, _summarize
from app.policy import normalize_policy


def test_dataset_has_diverse_perturbations():
    cases = generate_dataset(seed=42)
    cases_v2 = generate_dataset(seed=42, variants_per_perturbation=2)
    assert len(cases_v2) == 360
    assert len(cases) >= 180
    perturbations = {case['perturbation_type'] for case in cases}
    assert 'grammar_errors' in perturbations
    assert 'language_mix' in perturbations
    assert 'attachment_voice' in perturbations
    assert 'out_of_kb' in perturbations


def test_manifest_documents_period():
    manifest = load_manifest()
    assert manifest['total_cases'] >= 360
    assert manifest['period_start'] <= manifest['period_end']


def test_research_modes_include_four_variants():
    assert len(RESEARCH_MODES) == 4
    assert 'single_agent' in RESEARCH_MODES
    assert 'hybrid_grounded' in RESEARCH_MODES


def test_evaluate_case_tracks_perturbation():
    case = generate_dataset(seed=1)[0]
    policy = normalize_policy({
        'auto_accept_threshold': 0.8,
        'low_data_min_description_chars': 24,
        'mandatory_review_categories': [],
    })
    row = _evaluate_case(case, mode_name='rules_baseline', policy=policy)
    assert row['perturbation_type'] == case['perturbation_type']
    summary = _summarize('rules_baseline', [row])
    assert summary['total_cases'] == 1