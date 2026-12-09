from __future__ import annotations

from dataclasses import asdict
from typing import List, Tuple

import numpy as np

from .baselines import build_conservative_vector, build_greedy_vector
from .encoding import PlanCodec
from .evaluate import evaluate_vector
from .models import PlannerConfig, PlannerResult
from .readable import to_markdown_plan
from .repair import repair_plan


def sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -10.0, 10.0)))


def local_search(cfg: PlannerConfig, codec: PlanCodec, vector: np.ndarray, current_score: float, rng: np.random.Generator) -> Tuple[np.ndarray, float]:
    best_vec = vector.copy()
    best_score = current_score
    for _ in range(cfg.bpso.local_search_steps):
        candidate = best_vec.copy()
        flips = rng.integers(1, 4)
        idxs = rng.choice(len(candidate), size=flips, replace=False)
        candidate[idxs] = 1 - candidate[idxs]
        metrics, _, _ = evaluate_vector(cfg, candidate, codec, rng)
        if metrics.objective_total < best_score:
            best_vec = candidate
            best_score = metrics.objective_total
    return best_vec, best_score


def optimize(cfg: PlannerConfig) -> PlannerResult:
    rng = np.random.default_rng(cfg.bpso.seed)
    codec = PlanCodec(cfg)
    n = codec.total_size
    particles = cfg.bpso.particles
    velocity = rng.normal(0.0, 0.5, size=(particles, n))
    positions = np.zeros((particles, n), dtype=np.int8)

    seeds = [build_greedy_vector(cfg, codec), build_conservative_vector(cfg, codec)]
    for i in range(particles):
        if i < len(seeds):
            positions[i] = seeds[i]
        else:
            positions[i] = codec.random_vector(rng)

    personal_best = positions.copy()
    personal_scores = np.full(particles, np.inf)
    global_best = positions[0].copy()
    global_score = float("inf")

    for i in range(particles):
        metrics, _, _ = evaluate_vector(cfg, positions[i], codec, rng)
        personal_scores[i] = metrics.objective_total
        if metrics.objective_total < global_score:
            global_score = metrics.objective_total
            global_best = positions[i].copy()

    for _ in range(cfg.bpso.iterations):
        for i in range(particles):
            r1 = rng.random(n)
            r2 = rng.random(n)
            velocity[i] = (
                cfg.bpso.inertia * velocity[i]
                + cfg.bpso.c1 * r1 * (personal_best[i] - positions[i])
                + cfg.bpso.c2 * r2 * (global_best - positions[i])
            )
            probability = sigmoid(velocity[i])
            positions[i] = (rng.random(n) < probability).astype(np.int8)

            metrics, _, _ = evaluate_vector(cfg, positions[i], codec, rng)
            score = metrics.objective_total
            if score < personal_scores[i]:
                positions[i], score = local_search(cfg, codec, positions[i], score, rng)
                personal_best[i] = positions[i].copy()
                personal_scores[i] = score
                if score < global_score:
                    global_score = score
                    global_best = positions[i].copy()

    best_metrics, scenario_metrics, tensors = evaluate_vector(cfg, global_best, codec, rng)
    readable_plan = to_markdown_plan(cfg, tensors)
    metadata = {
        "num_dimensions": codec.total_size,
        "particles": cfg.bpso.particles,
        "iterations": cfg.bpso.iterations,
        "seed": cfg.bpso.seed,
    }
    return PlannerResult(
        best_vector=global_best.astype(int).tolist(),
        best_metrics=best_metrics,
        scenario_metrics=scenario_metrics,
        readable_plan=readable_plan,
        metadata=metadata,
    )
