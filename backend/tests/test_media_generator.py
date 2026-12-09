import json
from pathlib import Path

from app.research.generator import generate_dataset
from app.research.media_generator import (
    build_synthetic_live_bundle,
    render_handwritten_note,
    render_printed_form,
    render_voice_wav,
)


def test_build_synthetic_live_bundle_creates_media(tmp_path):
    cases = generate_dataset(seed=7, variants_per_perturbation=1)[:12]
    result = build_synthetic_live_bundle(seed=7, bundle_root=tmp_path / 'bundle', dataset=cases)

    assert result['total_cases'] == 12
    assert result['media_files'] >= 3
    manifest = json.loads((tmp_path / 'bundle' / 'manifest.json').read_text(encoding='utf-8'))
    assert manifest['seed'] == 7
    assert len(manifest['entries']) == 12

    attachment_cases = [e for e in manifest['entries'] if e['media_files']]
    assert attachment_cases
    first_file = tmp_path / 'bundle' / attachment_cases[0]['media_files'][0]['path']
    assert first_file.exists()


def test_render_printed_and_voice(tmp_path):
    case = generate_dataset(seed=1)[0]
    rng = __import__('random').Random(99)
    printed = render_printed_form(case, tmp_path / 'printed.png', rng)
    assert printed['kind'] == 'image_printed'
    assert (tmp_path / 'printed.png').exists()

    voice = render_voice_wav(case, tmp_path / 'voice.wav', rng)
    assert voice['kind'] == 'voice_message'
    assert voice['duration_sec'] > 3
    assert (tmp_path / 'voice.wav').stat().st_size > 1000

    hw = render_handwritten_note(case, tmp_path / 'hw.png', rng)
    assert hw['expected_ocr']
    assert (tmp_path / 'hw.png').exists()