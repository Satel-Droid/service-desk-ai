"""Человекочитаемое представление плана (Markdown-таблица по слотам)."""
from __future__ import annotations

from typing import Dict

import numpy as np

from .models import PlannerConfig


def to_markdown_plan(cfg: PlannerConfig, tensors: Dict[str, np.ndarray]) -> str:
    lines = ["# Человекочитаемый план метауправления", ""]
    for t, label in enumerate(cfg.slot_labels):
        lines.append(f"## Слот {t + 1}: {label}")
        reserve = "включен" if tensors["b"][t] == 1 else "выключен"
        lines.append(f"- Резервный режим: **{reserve}**")
        ai_enabled = [cfg.ticket_classes[c_idx].name for c_idx in range(cfg.num_classes) if tensors["a"][c_idx, t] == 1]
        overflow_enabled = [cfg.ticket_classes[c_idx].name for c_idx in range(cfg.num_classes) if tensors["e"][c_idx, t] == 1]
        lines.append(f"- AI-автообработка: {', '.join(ai_enabled) if ai_enabled else 'не включена'}")
        lines.append(f"- Overflow/эскалация: {', '.join(overflow_enabled) if overflow_enabled else 'не включена'}")
        lines.append("- Активные ресурсы:")
        any_resource = False
        for r_idx, resource in enumerate(cfg.resources):
            if tensors["x"][r_idx, t] != 1:
                continue
            any_resource = True
            assigned = np.where(tensors["y"][r_idx, :, t] == 1)[0]
            if len(assigned):
                cls_name = cfg.ticket_classes[int(assigned[0])].name
            else:
                cls_name = "не назначен"
            lines.append(f"  - {resource.name} -> {cls_name}")
        if not any_resource:
            lines.append("  - активных ресурсов нет")
        lines.append("")
    return "\n".join(lines)
