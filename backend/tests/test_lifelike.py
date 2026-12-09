from pathlib import Path

from app.research.lifelike.flow_generator import build_request_flow, generate_lifelike_cases
from app.research.lifelike.pipeline import build_lifelike_bundle
from app.research.generator import ARCHETYPES, build_case


def test_request_flow_has_channels_and_persona():
    case = build_case(ARCHETYPES[0], 'attachment_voice', variant=3, seed=42)
    flow = build_request_flow(case, seed=42)
    assert flow['flow_key']
    assert flow['persona']['name']
    assert flow['events']
    assert flow['channel_sequence']
    assert any(e.get('kind') in {'audio', 'image', 'portal', 'email', 'chat', 'note'} for e in flow['events'])


def test_generate_lifelike_cases_non_empty():
    cases = generate_lifelike_cases(seed=7, variants_per_flow=1)
    assert len(cases) >= len(ARCHETYPES)  # at least one flow per archetype set
    assert all('request_flow' in c for c in cases[:5])
    assert all(c['id'].startswith('life_') for c in cases[:5])


def test_build_lifelike_bundle_quick_slice(tmp_path: Path):
    result = build_lifelike_bundle(
        seed=11,
        mode='generate',
        variants_per_flow=1,
        prefer_comfy=False,
        max_cases=6,
        bundle_root=tmp_path / 'lifelike',
    )
    assert result['total_cases'] == 6
    assert result['total_media_files'] >= 1
    root = Path(result['path'])
    assert (root / 'manifest.json').exists()
    assert (root / 'cases' / 'dataset_lifelike.json').exists()
    # at least one media file on disk
    media_files = list((root / 'media').rglob('*'))
    assert any(p.is_file() for p in media_files)
