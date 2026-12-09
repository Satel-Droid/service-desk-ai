"""Кодирование плана ресурсов в бинарный вектор для BPSO.

Вектор = конкатенация тензоров: x[r,t] — ресурс r работает в слоте t; y[r,c,t] —
ресурс r назначен на класс заявок c; a[c,t] — включена автообработка AI; e[c,t] —
разрешён overflow (внешний подрядчик); b[t] — включён резерв. ``PlanCodec`` переводит
вектор ↔ тензоры.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

import numpy as np

from .models import PlannerConfig


@dataclass
class PlanSlices:
    x: slice
    y: slice
    a: slice
    e: slice
    b: slice


class PlanCodec:
    """Encodes a flattened binary vector into plan tensors.

    x[r, t]          resource active in slot
    y[r, c, t]       resource assigned to class in slot
    a[c, t]          AI auto-processing enabled
    e[c, t]          overflow enabled
    b[t]             reserve mode enabled
    """

    def __init__(self, config: PlannerConfig):
        self.cfg = config
        r, c, t = config.num_resources, config.num_classes, config.num_slots
        size_x = r * t
        size_y = r * c * t
        size_a = c * t
        size_e = c * t
        size_b = t
        self.slices = PlanSlices(
            x=slice(0, size_x),
            y=slice(size_x, size_x + size_y),
            a=slice(size_x + size_y, size_x + size_y + size_a),
            e=slice(size_x + size_y + size_a, size_x + size_y + size_a + size_e),
            b=slice(size_x + size_y + size_a + size_e, size_x + size_y + size_a + size_e + size_b),
        )
        self.total_size = self.slices.b.stop
        self.shape_x = (r, t)
        self.shape_y = (r, c, t)
        self.shape_a = (c, t)
        self.shape_e = (c, t)
        self.shape_b = (t,)

    def random_vector(self, rng: np.random.Generator) -> np.ndarray:
        return rng.integers(0, 2, self.total_size, dtype=np.int8)

    def decode(self, vector: np.ndarray) -> Dict[str, np.ndarray]:
        vector = np.asarray(vector, dtype=np.int8).reshape(-1)
        return {
            "x": vector[self.slices.x].reshape(self.shape_x).copy(),
            "y": vector[self.slices.y].reshape(self.shape_y).copy(),
            "a": vector[self.slices.a].reshape(self.shape_a).copy(),
            "e": vector[self.slices.e].reshape(self.shape_e).copy(),
            "b": vector[self.slices.b].reshape(self.shape_b).copy(),
        }

    def encode(self, tensors: Dict[str, np.ndarray]) -> np.ndarray:
        parts = [
            np.asarray(tensors["x"], dtype=np.int8).reshape(-1),
            np.asarray(tensors["y"], dtype=np.int8).reshape(-1),
            np.asarray(tensors["a"], dtype=np.int8).reshape(-1),
            np.asarray(tensors["e"], dtype=np.int8).reshape(-1),
            np.asarray(tensors["b"], dtype=np.int8).reshape(-1),
        ]
        return np.concatenate(parts)
