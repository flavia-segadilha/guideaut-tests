"""Configuração compartilhada das suítes de API e de UI do GuideAut.

As URLs vêm de variáveis de ambiente para que a mesma suíte rode contra
qualquer instância (local por padrão, como no documento de testes):

    GUIDEAUT_API_URL  (padrão: http://localhost:8080)
    GUIDEAUT_WEB_URL  (padrão: http://localhost:5173)
"""

import os
import uuid

import requests

API_URL = os.environ.get("GUIDEAUT_API_URL", "http://localhost:8080").rstrip("/")
WEB_URL = os.environ.get("GUIDEAUT_WEB_URL", "http://localhost:5173").rstrip("/")

# Usuários criados pelo DataInitializer do backend (seed)
ADMIN = {"email": "admin@guideaut.com", "password": "admin123"}
USER1 = {"email": "user1@guideaut.com", "password": "user123"}

TIMEOUT = 15  # segundos por requisição HTTP


def unique_email(prefix: str = "qa") -> str:
    """E-mail único por execução: garante independência entre testes e
    permite rodar a suíte várias vezes sem reiniciar o banco."""
    return f"{prefix}.{uuid.uuid4().hex[:10]}@teste.com"


def api_login(email: str, password: str) -> requests.Response:
    return requests.post(
        f"{API_URL}/auth/login",
        json={"email": email, "password": password},
        timeout=TIMEOUT,
    )


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


