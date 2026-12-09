"""Pydantic-модели запросов исследовательского контура (серверная валидация диапазонов → 422)."""
from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from . import engine

StrategyId = Literal['greedy', 'conservative', 'hybrid_bpso', 'bpso_pure', 'bpso_pure_eq', 'random_search']
L = engine.LIMITS


class ParamsModel(BaseModel):
    lambda_cvar: Optional[float] = Field(None, ge=L['lambda_cvar'][0], le=L['lambda_cvar'][1], description='λ')
    risk_alpha: Optional[float] = Field(None, ge=L['risk_alpha'][0], le=L['risk_alpha'][1], description='α')
    particles: Optional[int] = Field(None, ge=L['particles'][0], le=L['particles'][1])
    iterations: Optional[int] = Field(None, ge=L['iterations'][0], le=L['iterations'][1])
    inertia: Optional[float] = Field(None, ge=L['inertia'][0], le=L['inertia'][1], description='w')
    c1: Optional[float] = Field(None, ge=L['c1'][0], le=L['c1'][1])
    c2: Optional[float] = Field(None, ge=L['c2'][0], le=L['c2'][1])
    local_search_steps: Optional[int] = Field(None, ge=L['local_search_steps'][0], le=L['local_search_steps'][1])


class WorkloadModel(BaseModel):
    preset: Literal['chapter4'] = 'chapter4'
    scale: float = Field(1.0, ge=L['scale'][0], le=L['scale'][1])
    probabilities: Optional[Dict[str, float]] = None
    enabled: Optional[Dict[str, bool]] = None

    @field_validator('probabilities')
    @classmethod
    def _probs(cls, v):
        if v is not None:
            for key, p in v.items():
                if not 0.0 <= float(p) <= 1.0:
                    raise ValueError(f'вероятность сценария {key} должна быть в диапазоне 0…1')
        return v


class RunRequest(BaseModel):
    mode: Literal['custom', 'table12'] = 'custom'
    strategies: List[StrategyId] = Field(default_factory=lambda: list(engine.DEFAULT_STRATEGIES), min_length=1)
    params: ParamsModel = Field(default_factory=ParamsModel)
    seed: Optional[int] = Field(None, ge=L['seed'][0], le=L['seed'][1])
    seeds_mode: Literal['single', 'preset', 'offset', 'list'] = 'single'
    repeats: int = Field(1, ge=L['repeats'][0], le=L['repeats'][1])
    seeds: Optional[List[int]] = None
    noise_reevals: int = Field(100, ge=L['noise_reevals'][0], le=L['noise_reevals'][1])
    landscape_K: int = Field(20, ge=L['landscape_K'][0], le=L['landscape_K'][1])
    direction_seed: int = Field(0, ge=0, le=L['seed'][1])
    trace: bool = True
    rastrigin: bool = True
    workload: Optional[WorkloadModel] = None
    force: bool = False

    @field_validator('seeds')
    @classmethod
    def _seeds(cls, v):
        if v is None:
            return v
        if not 1 <= len(v) <= L['repeats'][1]:
            raise ValueError('в списке seed должно быть от 1 до 30 значений')
        for s in v:
            if not L['seed'][0] <= int(s) <= L['seed'][1]:
                raise ValueError('seed должен быть в диапазоне 0…10 000 000')
        if len(set(v)) != len(v):
            raise ValueError('seed в списке не должны повторяться')
        return v

    @field_validator('strategies')
    @classmethod
    def _uniq(cls, v):
        if len(set(v)) != len(v):
            raise ValueError('стратегии не должны повторяться')
        return v

    @model_validator(mode='after')
    def _list_mode(self):
        if self.seeds_mode == 'list' and not self.seeds:
            raise ValueError('для режима «явный список» нужен список seed')
        return self

    def normalized(self) -> dict:
        """Нормализованный запрос: параметры дополнены значениями из default_config.yaml."""
        defaults = engine.default_params()
        if self.mode == 'table12':
            params = {k: v for k, v in defaults.items() if k != 'seed'}
            return {
                'mode': 'table12', 'strategies': list(engine.TABLE12_STRATEGIES), 'params': params,
                'seeds': [defaults['seed']], 'noise_reevals': self.noise_reevals, 'landscape_K': self.landscape_K,
                'direction_seed': self.direction_seed, 'trace': True, 'rastrigin': True, 'workload': None,
            }
        params = {k: (getattr(self.params, k) if getattr(self.params, k) is not None else defaults[k])
                  for k in defaults if k != 'seed'}
        seed0 = self.seed if self.seed is not None else defaults['seed']
        if self.seeds_mode == 'preset':
            seeds = list(engine.PRESET_SEEDS)
        elif self.seeds_mode == 'offset':
            seeds = [seed0 + i for i in range(self.repeats)]
        elif self.seeds_mode == 'list':
            seeds = [int(s) for s in self.seeds]
        else:
            seeds = [seed0]
        workload = self.workload.model_dump(exclude_none=True) if self.workload else None
        if workload is not None:
            workload.pop('preset', None)
            from . import workload as rc_workload
            if not rc_workload.is_modified(workload):
                workload = None
        strategies = [s for s in engine.STRATEGY_ORDER if s in self.strategies]
        return {
            'mode': 'custom', 'strategies': strategies, 'params': params, 'seeds': seeds,
            'noise_reevals': self.noise_reevals, 'landscape_K': self.landscape_K, 'direction_seed': self.direction_seed,
            'trace': self.trace, 'rastrigin': self.rastrigin, 'workload': workload,
        }


class ApplyRequest(BaseModel):
    strategy: StrategyId = 'hybrid_bpso'
    seed: Optional[int] = Field(None, ge=L['seed'][0], le=L['seed'][1])


class LandscapeRequest(BaseModel):
    run_id: str
    strategy: Optional[StrategyId] = None
    K: int = Field(20, ge=L['landscape_K'][0], le=L['landscape_K'][1])
    direction_seed: int = Field(0, ge=0, le=L['seed'][1])


class ZipRequest(BaseModel):
    pngs: Dict[str, str] = Field(default_factory=dict, description='имя → data:image/png;base64,…')
