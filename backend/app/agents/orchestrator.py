"""Оркестратор AI-анализа заявки (мультиагентный конвейер).

Порядок: intake (нормализация текста и сигналы) → triage (категория, приоритет,
уверенность) → routing (группа исполнителей) → verifier (нужна ли проверка человеком
по политике) → LLM-обогащение (объяснение и следующий шаг с опорой на базу знаний).
Без ключа LLM всё работает детерминированно (offline fallback).
"""
from typing import Dict

from app.agents import intake_agent, routing_agent, triage_agent, verifier_agent
from app.agents.llm_client import enrich_assessment
from app.config import settings


# Главная функция AI-анализа: возвращает категорию, приоритет, группу, уверенность,
# объяснение, следующий шаг, флаг проверки человеком и цитаты.
def run(ticket: Dict, knowledge_context: dict | None = None, policy_settings: dict | None = None) -> Dict:
    intake = intake_agent.run(ticket)
    triage = triage_agent.run(ticket, intake)
    routing = routing_agent.run(ticket, triage)
    verification = verifier_agent.run(ticket, intake, triage, routing, policy_settings=policy_settings)
    llm_enrichment = enrich_assessment(
        ticket,
        {
            'category': triage['category'],
            'priority': triage['priority'],
            'assigned_group': routing['assigned_group'],
            'confidence': triage['confidence'],
            'needs_human_review': verification['needs_human_review'],
            'explanation': triage['explanation'],
        },
        knowledge_context=knowledge_context,
    )

    explanation = ' | '.join(
        [
            f"triage: {triage['explanation']}",
            f"routing: {routing['routing_reason']}",
            f"verification: {verification['verification_reason']}",
        ]
    )

    return {
        'category': triage['category'],
        'priority': triage['priority'],
        'assigned_group': routing['assigned_group'],
        'confidence': triage['confidence'],
        'explanation': llm_enrichment['explanation'] or explanation,
        'next_step': llm_enrichment['next_step'],
        'needs_human_review': verification['needs_human_review'],
        'source': llm_enrichment['source'],
        'version': settings.ai_prompt_version,
        'grounding_status': llm_enrichment.get('grounding_status', 'no_context'),
        'retrieval_query': llm_enrichment.get('retrieval_query', ''),
        'citations': llm_enrichment.get('citations', []),
        'debug_summary': explanation,
    }
