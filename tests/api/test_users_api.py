"""API — Cadastro (RF-02), perfil (RF-11), gestão de usuários (RF-06) e auditoria (RF-08)."""

import json

import pytest
import requests

from support import ADMIN, API_URL, TIMEOUT, api_login, bearer, unique_email

pytestmark = pytest.mark.api


def _cadastrar(nome, email, password):
    return requests.post(f"{API_URL}/users",
                         json={"nome": nome, "email": email, "password": password},
                         timeout=TIMEOUT)


def _logs(admin_token, evento):
    r = requests.get(f"{API_URL}/audit/logs", headers=bearer(admin_token), timeout=TIMEOUT)
    assert r.status_code == 200
    return [e for e in r.json() if e["event"] == evento]


def _alterar_status(admin_token, user_id, status):
    return requests.patch(f"{API_URL}/admin/users/{user_id}/status",
                          json={"status": status}, headers=bearer(admin_token), timeout=TIMEOUT)


# ---------------------------------------------------------------- RF-02 cadastro

def test_ct01_cadastro_com_dados_validos():
    email = unique_email("anaclara")
    r = _cadastrar("Ana Clara Souza", email, "SenhaForte#2026")

    assert r.status_code == 201
    corpo = r.json()
    assert corpo["email"] == email
    assert corpo["nome"] == "Ana Clara Souza"
    assert corpo["roles"] == ["USER"]
    assert corpo["status"] == "ACTIVE"
    assert "password" not in corpo and "passwordHash" not in corpo
    # o usuário criado consegue autenticar
    assert api_login(email, "SenhaForte#2026").status_code == 200


def test_ct02_cadastro_senha_abaixo_do_minimo_retorna_400():
    """AVL: 5 caracteres (limite inferior - 1)."""
    email = unique_email("carlos")
    r = _cadastrar("Carlos Alberto", email, "12345")

    assert r.status_code == 400
    assert r.json()["error"] == "Bad Request"
    assert api_login(email, "12345").status_code == 401, "nenhum usuário deve ter sido criado"


def test_ct03_cadastro_senha_no_limite_exato_minimo():
    """AVL: exatamente 6 caracteres é aceito."""
    email = unique_email("marcos")
    r = _cadastrar("Marcos Lima", email, "123456")

    assert r.status_code == 201
    assert r.json()["email"] == email


def test_ct04_cadastro_email_duplicado_retorna_409_sem_alterar_original():
    r = _cadastrar("Novo Administrador", ADMIN["email"], "senha123456")

    assert r.status_code == 409
    assert r.json()["error"] == "Conflict"
    # o registro existente não foi alterado: a senha original continua valendo
    assert api_login(**ADMIN).status_code == 200
    assert api_login(ADMIN["email"], "senha123456").status_code == 401


# ---------------------------------------------------------------- RF-11 perfil

def test_ct12_biografia_com_500_caracteres(novo_usuario):
    token = api_login(novo_usuario["email"], novo_usuario["password"]).json()["accessToken"]
    bio = ("abc123XYZ0" * 50)  # exatamente 500 caracteres alfanuméricos
    assert len(bio) == 500

    r = requests.patch(f"{API_URL}/users/me", json={"bio": bio},
                       headers=bearer(token), timeout=TIMEOUT)

    assert r.status_code == 200
    assert r.json()["bio"] == bio
    assert requests.get(f"{API_URL}/me", headers=bearer(token), timeout=TIMEOUT).json()["bio"] == bio


# ---------------------------------------------------------------- RF-06 / RF-01 / RF-08

def test_ct19_bloqueio_e_reativacao_afetam_login(admin_token, novo_usuario):
    email, senha, uid = novo_usuario["email"], novo_usuario["password"], novo_usuario["id"]

    r = _alterar_status(admin_token, uid, "BLOCKED")
    assert r.status_code == 200
    assert r.json()["status"] == "BLOCKED"

    # CT-05 regra R2. O documento espera 401; o backend implementa 403
    # ("Usuário não está ativo") e o frontend trata o 403 com mensagem própria.
    bloqueado = api_login(email, senha)
    assert bloqueado.status_code == 403
    assert "accessToken" not in bloqueado.text

    r = _alterar_status(admin_token, uid, "ACTIVE")
    assert r.status_code == 200
    assert r.json()["status"] == "ACTIVE"
    assert api_login(email, senha).status_code == 200


def test_ct05_r3_conta_pending_nao_autentica(admin_token, novo_usuario):
    """CT-05 regra R3: credenciais corretas + PENDING -> acesso negado."""
    assert _alterar_status(admin_token, novo_usuario["id"], "PENDING").status_code == 200

    r = api_login(novo_usuario["email"], novo_usuario["password"])

    assert r.status_code == 403
    assert "accessToken" not in r.text


def test_ct20_auditoria_registra_bloqueio_pelo_admin(admin_token, novo_usuario):
    assert _alterar_status(admin_token, novo_usuario["id"], "BLOCKED").status_code == 200

    eventos = [e for e in _logs(admin_token, "ADMIN_UPDATE_USER_STATUS")
               if json.loads(e["details"] or "{}").get("targetUserId") == novo_usuario["id"]]

    assert len(eventos) == 1
    evento = eventos[0]
    assert evento["user"] == ADMIN["email"]                       # ator
    assert json.loads(evento["details"])["newStatus"] == "BLOCKED"  # ação + alvo
    assert evento["severity"] == "warning"
    assert evento["timestamp"]

    # imutabilidade: a API não oferece remoção/edição de registros de auditoria
    for metodo in (requests.delete, requests.put, requests.patch):
        r = metodo(f"{API_URL}/audit/logs/{evento['id']}", headers=bearer(admin_token),
                   json={}, timeout=TIMEOUT)
        assert r.status_code in (404, 405), f"{metodo.__name__.upper()} respondeu {r.status_code}"


def test_ct18_reset_de_senha_pelo_admin(admin_token, novo_usuario):
    """O backend gera uma senha temporária aleatória e responde 204 (o documento
    previa 200 e senha escolhida pelo admin). Verificamos o efeito: a senha antiga
    deixa de funcionar e o evento é auditado com ator e alvo."""
    r = requests.post(f"{API_URL}/admin/users/{novo_usuario['id']}/reset-password",
                      headers=bearer(admin_token), timeout=TIMEOUT)

    assert r.status_code == 204
    assert api_login(novo_usuario["email"], novo_usuario["password"]).status_code == 401

    eventos = [e for e in _logs(admin_token, "ADMIN_RESET_USER_PASSWORD")
               if json.loads(e["details"] or "{}").get("targetUserId") == novo_usuario["id"]]
    assert len(eventos) == 1 and eventos[0]["user"] == ADMIN["email"]


def test_alterar_status_de_usuario_inexistente_retorna_404(admin_token):
    """RF-06 (novo, cenário de erro): alvo inexistente."""
    r = _alterar_status(admin_token, "00000000-0000-0000-0000-000000000000", "BLOCKED")

    assert r.status_code == 404
    assert r.json()["error"] == "Not Found"
