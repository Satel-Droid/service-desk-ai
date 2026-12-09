"""CLI-обёртка: ``python -m app.research.runner`` — запустить исследовательский прогон."""
from __future__ import annotations

import json

from app.research.service import run_research_suite


def main() -> None:
    payload = run_research_suite()
    print(json.dumps(payload['summary'], ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

