"""Fixtures compartilhadas pelas suítes de API e de UI (ver support.py)."""

import pytest
import requests

from support import ADMIN, API_URL, TIMEOUT, USER1, api_login, unique_email


@pytest.fixture(scope="session", autouse=True)
def _backend_disponivel():
    """Falha cedo, com mensagem clara, se o backend não estiver no ar."""
    try:
        requests.get(f"{API_URL}/v3/api-docs", timeout=TIMEOUT).raise_for_status()
    except requests.RequestException as exc:
        pytest.exit(
            f"Backend indisponível em {API_URL} ({exc}). "
            "Suba o sistema conforme o README (python scripts/run_suite.py "
            "faz isso automaticamente).",
            returncode=3,
        )


@pytest.fixture(scope="session")
def admin_token() -> str:
    r = api_login(**ADMIN)
    assert r.status_code == 200, f"login do admin falhou: {r.status_code} {r.text}"
    return r.json()["accessToken"]


@pytest.fixture(scope="session")
def user1_token() -> str:
    r = api_login(**USER1)
    assert r.status_code == 200, f"login do user1 falhou: {r.status_code} {r.text}"
    return r.json()["accessToken"]


@pytest.fixture
def novo_usuario() -> dict:
    """Cria um usuário descartável (papel USER) via API pública.

    Testes que alteram estado de conta (bloqueio, reset de senha) usam este
    usuário em vez dos usuários do seed, para não interferirem uns nos outros.
    """
    dados = {"nome": "Usuario QA", "email": unique_email(), "password": "Senha#123"}
    r = requests.post(f"{API_URL}/users", json=dados, timeout=TIMEOUT)
    assert r.status_code == 201, f"pré-condição falhou: {r.status_code} {r.text}"
    return {**dados, "id": r.json()["id"]}
