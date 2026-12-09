---
slug: workstation-bsod-recovery
title: Workstation BSOD and BIOS rollback checklist
summary: Восстановление ноутбука или рабочей станции после BSOD, неудачного BIOS update или сбоя загрузки Windows.
source_type: runbook
tags:
  - workstation
  - bios
  - bsod
  - hardware
---
# Сценарий

После обновления BIOS или Windows ноутбук инженера уходит в BSOD, зависает на логотипе или не загружается рабочее место.

## Что проверить

1. Код ошибки BSOD и момент появления.
2. Был ли обновлён BIOS, драйвер storage или security agent.
3. Можно ли загрузиться в safe mode или recovery.

## Маршрутизация и приоритет

- Полевой саппорт для single-user кейса.
- Если устройство критично для CAD, чертежей или production line, повышать приоритет.

## Следующий шаг

Оператор должен зафиксировать модель устройства, версию BIOS и последний успешный boot.
