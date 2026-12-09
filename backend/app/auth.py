"""Аутентификация и авторизация на уровне FastAPI-зависимостей.

* ``get_bearer_token`` — достаёт токен сессии из заголовка ``Authorization: Bearer``
  или из query-параметра ``access_token`` (для ``<img>``/``<audio>``, которые не умеют
  передавать заголовки);
* ``get_current_user`` — по токену находит пользователя (таблица ``sessions``);
* ``require_roles(...)`` — фабрика зависимостей, пропускающая только указанные роли.
"""
from __future__ import annotations

from typing import Callable

from fastapi import Depends, Header, HTTPException, Query, status

from app import repository


def get_bearer_token(
    authorization: str | None = Header(default=None),
    access_token: str | None = Query(
        default=None,
        description='Optional token for <img>/<audio> tags that cannot send Authorization headers',
    ),
) -> str:
    """Accept Bearer header or access_token query (media previews / downloads in new tab)."""
    if authorization:
        scheme, _, token = authorization.partition(' ')
        if scheme.lower() == 'bearer' and token.strip():
            return token.strip()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Bearer token required',
        )

    if access_token and access_token.strip():
        return access_token.strip()

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail='Authentication required',
    )


def get_current_user(token: str = Depends(get_bearer_token)) -> dict:
    user = repository.get_user_by_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Session expired or invalid',
        )
    return user


def require_roles(*roles: str) -> Callable:
    def dependency(user: dict = Depends(get_current_user)) -> dict:
        if user['role'] not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail='Insufficient permissions',
            )
        return user

    return dependency
