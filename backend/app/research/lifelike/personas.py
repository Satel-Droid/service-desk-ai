"""Personas and channel templates for lifelike request narratives (RU)."""

from __future__ import annotations

PERSONAS = [
    {
        'name': 'Иванова Анна Александровна',
        'short': 'Иванова А. А.',
        'role': 'бухгалтер',
        'department': 'Бухгалтерия',
        'phone': '+7 (495) 100-22-31',
        'email': 'a.ivanova@corp.example',
        'style': 'formal',
        'gender': 'female',
        # VoiceDesign instruct in English (control language); spoken TTS text stays Russian
        'voice_instruct': (
            'A woman in her late 30s, calm professional accountant tone, clear diction, '
            'medium pace, slightly tired but polite office manner, speak Russian fluently.'
        ),
    },
    {
        'name': 'Петров Иван Сергеевич',
        'short': 'Петров И. С.',
        'role': 'руководитель филиала',
        'department': 'Филиал Север',
        'phone': '+7 (812) 450-11-08',
        'email': 'i.petrov@corp.example',
        'style': 'urgent',
        'gender': 'male',
        'voice_instruct': (
            'A man aged 45–50, branch manager, confident and slightly irritated, '
            'faster pace, firm business tone, lower pitch, urgent but not shouting, speak Russian fluently.'
        ),
    },
    {
        'name': 'Сидорова Мария Константиновна',
        'short': 'Сидорова М. К.',
        'role': 'менеджер по продажам',
        'department': 'Продажи',
        'phone': '+7 (495) 200-55-17',
        'email': 'm.sidorova@corp.example',
        'style': 'colloquial',
        'gender': 'female',
        'voice_instruct': (
            'A woman aged 28–32, lively conversational sales tone, light emotion, '
            'warm mid pitch, friendly human helpdesk call, speak Russian fluently.'
        ),
    },
    {
        'name': 'Козлов Дмитрий Павлович',
        'short': 'Козлов Д. П.',
        'role': 'кладовщик',
        'department': 'Склад',
        'phone': '+7 (495) 330-40-12',
        'email': 'd.kozlov@corp.example',
        'style': 'brief',
        'gender': 'male',
        'voice_instruct': (
            'A man aged 35–40, warehouse worker, short clipped delivery, slightly lower pitch, '
            'plain speech, as if calling from a warehouse, speak Russian fluently.'
        ),
    },
    {
        'name': 'Морозова Елена Викторовна',
        'short': 'Морозова Е. В.',
        'role': 'ассистент директора',
        'department': 'Приёмная',
        'phone': '+7 (495) 100-00-01',
        'email': 'e.morozova@corp.example',
        'style': 'formal',
        'gender': 'female',
        'voice_instruct': (
            'A woman aged 30–35, executive assistant, soft polite tone, calm pace, '
            'careful diction, office courtesy, speak Russian fluently.'
        ),
    },
    {
        'name': 'Ахметов Руслан Игоревич',
        'short': 'Ахметов Р. И.',
        'role': 'инженер',
        'department': 'Инженерный отдел',
        'phone': '+7 (495) 410-77-20',
        'email': 'r.akhmetov@corp.example',
        'style': 'technical',
        'gender': 'male',
        'voice_instruct': (
            'A man aged 30–35, engineer, calm technical tone, steady pace, precise wording, '
            'neutral emotion, mid pitch, like explaining an IT issue to helpdesk, speak Russian fluently.'
        ),
    },
]

# Multi-turn channel mix probabilities for "request flow"
FLOW_TEMPLATES = [
    {
        'key': 'portal_then_scan',
        'channels': ['portal', 'scan_printed'],
        'narrative': 'Сначала короткий тикет в портале, затем скан служебной записки.',
    },
    {
        'key': 'voice_then_portal',
        'channels': ['voice', 'portal'],
        'narrative': 'Голосовое обращение с уточнением текстом в портале.',
    },
    {
        'key': 'email_scan_voice',
        'channels': ['email', 'scan_handwritten', 'voice'],
        'narrative': 'Письмо на SD, рукописная записка и голосовое уточнение.',
    },
    {
        'key': 'walkin_scan',
        'channels': ['walk_in', 'scan_printed'],
        'narrative': 'Личное обращение + скан акта/заявки.',
    },
    {
        'key': 'chat_portal',
        'channels': ['chat', 'portal'],
        'narrative': 'Чат с первой линии, затем формализованная заявка.',
    },
    {
        'key': 'voice_only_stress',
        'channels': ['voice'],
        'narrative': 'Только голосовое обращение (стресс-кейс для STT).',
    },
    {
        'key': 'scan_only',
        'channels': ['scan_printed'],
        'narrative': 'Только скан печатной заявки без текстового описания.',
    },
    {
        'key': 'handwritten_only',
        'channels': ['scan_handwritten'],
        'narrative': 'Только рукописная записка.',
    },
]

CHANNEL_LABELS = {
    'portal': 'Портал самообслуживания',
    'email': 'E-mail',
    'voice': 'Голосовое обращение',
    'chat': 'Чат с 1-й линией',
    'walk_in': 'Личное обращение',
    'scan_printed': 'Скан печатной заявки',
    'scan_handwritten': 'Фото рукописной записки',
    'screenshot': 'Скриншот ошибки',
}
