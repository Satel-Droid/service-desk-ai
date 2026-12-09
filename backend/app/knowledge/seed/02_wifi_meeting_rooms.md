---
slug: wifi-meeting-room-stability
title: Wi-Fi packet loss playbook for meeting rooms
summary: Пошаговая проверка переговорных и зон с нестабильным Wi-Fi, когда обрываются Teams или звонки клиента.
source_type: runbook
tags:
  - wifi
  - wireless
  - meeting-room
  - teams
---
# Симптомы

В переговорных или open space плавает Wi-Fi, звонки Teams рвутся, демонстрации для клиента проходят с packet loss и потерей голоса.

## Что проверить

1. AP health, количество клиентов и ошибки по radio.
2. События roaming и overlap соседних точек.
3. Скачки latency и packet loss на uplink.
4. Жалобы только в одной переговорной или по этажу целиком.

## Рекомендация по маршрутизации

- Инциденты этого класса маршрутизируются в сетевую эксплуатацию.
- Если сорвана клиентская встреча или затронуты несколько переговорных, нужен высокий приоритет.
- При повторяемости инцидента открыть Problem record на wireless design.
