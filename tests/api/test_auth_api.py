"""API — Autenticação (RF-01) e controle de acesso (RF-07)."""

import uuid

import pytest
import requests

from support import ADMIN, API_URL, TIMEOUT, USER1, api_login, bearer

pytestmark = pytest.mark.api


def _logs_auditoria(admin_token):
    r = requests.get(f"{API_URL}/audit/logs", headers=bearer(admin_token), timeout=TIMEOUT)
    assert r.status_code == 200
    return r.json()


def test_ct05_r1_login_valido_emite_tokens_jwt():
    """CT-05 regra R1: credenciais corretas + ACTIVE -> sucesso com par de tokens."""
    r = api_login(**ADMIN)

    assert r.status_code == 200
    corpo = r.json()
    assert corpo["accessToken"].count(".") == 2, "accessToken deve ser um JWT (header.payload.assinatura)"
    assert corpo["refreshToken"]

    me = requests.get(f"{API_URL}/me", headers=bearer(corpo["accessToken"]), timeout=TIMEOUT)
    assert me.status_code == 200
    assert me.json()["email"] == ADMIN["email"]
    assert "ADMIN" in me.json()["roles"]


def test_ct11_login_senha_incorreta_retorna_401_e_audita():
    """CT-11: senha errada -> 401, sem tokens, e evento LOGIN_FAILED na auditoria."""
    marcador = f"pytest-ct11-{uuid.uuid4().hex[:8]}"  # identifica o evento desta execução
    r = requests.post(
        f"{API_URL}/auth/login",
        json={"email": ADMIN["email"], "password": "senhaErrada999"},
        headers={"User-Agent": marcador},
        timeout=TIMEOUT,
    )

    assert r.status_code == 401
    assert "accessToken" not in r.text
    # Mensagem genérica: o corpo de erro não expõe stack trace nem detalhes internos
    assert "Exception" not in r.text and "at com.guideaut" not in r.text

    admin_token = api_login(**ADMIN).json()["accessToken"]
    eventos = [e for e in _logs_auditoria(admin_token) if e["userAgent"] == marcador]
    assert any(e["event"] == "LOGIN_FAILED" and e["user"] == ADMIN["email"] for e in eventos)


def test_login_email_inexistente_retorna_401_igual_senha_errada():
    """NF-02 (novo): e-mail inexistente responde igual a senha errada (anti-enumeração)."""
    inexistente = api_login("ninguem.aqui@teste.com", "qualquer123")
    senha_errada = api_login(USER1["email"], "qualquer123")

    assert inexistente.status_code == senha_errada.status_code == 401


def test_rota_privada_sem_token_e_negada():
    """RF-07 (novo): GET /me sem JWT não pode devolver dados."""
    r = requests.get(f"{API_URL}/me", timeout=TIMEOUT)

    assert r.status_code in (401, 403)
    assert "email" not in r.text


def test_ct10_usuario_comum_recebe_403_em_rotas_admin(user1_token):
    """CT-10 / RP-02: USER chamando a API administrativa diretamente -> 403."""
    for rota in ("/admin/users", "/audit/logs", "/admin/reports"):
        r = requests.get(f"{API_URL}{rota}", headers=bearer(user1_token), timeout=TIMEOUT)
        assert r.status_code == 403, f"{rota} respondeu {r.status_code}"


def test_ct10_admin_acessa_listagem_paginada(admin_token):
    """CT-10 (contraprova): ADMIN acessa GET /admin/users e recebe página com os usuários do seed."""
    r = requests.get(f"{API_URL}/admin/users", headers=bearer(admin_token),
                     params={"size": 100}, timeout=TIMEOUT)

    assert r.status_code == 200
    emails = {u["email"] for u in r.json()["content"]}
    assert {ADMIN["email"], USER1["email"]} <= emails
