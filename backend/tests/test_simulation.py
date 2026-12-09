from app.simulation.calibrate import build_default_calibration, calibrate_from_research
from app.simulation.engine import run_replication
from app.simulation.models import SimulationConfig
from app.simulation.service import run_simulation, run_sweep
from app.simulation.sweep import defense_grid_params


def test_replication_is_deterministic():
    config = SimulationConfig(seed=42, replications=1, horizon_slots=8, arrival_multiplier=1.0)
    calibration = build_default_calibration()
    a = run_replication(config, calibration, replication_id=0)
    b = run_replication(config, calibration, replication_id=0)
    assert a.to_dict() == b.to_dict()
    assert a.tickets_generated > 0


def test_run_simulation_metrics_shape():
    result = run_simulation(
        {
            'replications': 5,
            'seed': 7,
            'arrival_multiplier': 1.0,
            'triage_mode': 'hybrid_grounded',
            'defense_grid': True,
        }
    )
    assert result['kind'] == 'single_run'
    assert 'sla_violation_rate' in result['metrics']
    assert 'mean' in result['metrics']['sla_violation_rate']
    assert 'ci95_low' in result['metrics']['sla_violation_rate']
    assert result['metrics']['triage_accuracy']['mean'] > 0


def test_defense_sweep_and_sensitivity():
    assert len(defense_grid_params()) == 16
    result = run_sweep(
        {
            'replications': 4,
            'seed': 3,
            'defense_grid': True,
        }
    )
    assert result['kind'] == 'sweep'
    assert result['grid_size'] == 16
    assert len(result['cells']) == 16
    assert result['sensitivity_rank']
    assert result['cells'][0]['metrics']['sla_violation_rate']['mean'] >= 0


def test_calibrate_writes_payload():
    payload = calibrate_from_research()
    assert 'modes' in payload
    assert 'hybrid_grounded' in payload['modes']
