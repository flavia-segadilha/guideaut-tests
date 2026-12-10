"""API — Moderação de denúncias (RF-10): transição PENDING -> RESOLVED."""

import json
import uuid

import pytest
import requests

from support import API_URL, TIMEOUT, bearer

pytestmark = pytest.mark.api


@pytest.fixture
def comentario(user1_token) -> dict:
    """Pré-condição do CT-09: existe um comentário para ser denunciado."""
    rec = requests.post(f"{API_URL}/recomendacoes", headers=bearer(user1_token), timeout=TIMEOUT, json={
        "titulo": f"Rec denúncia {uuid.uuid4().hex[:6]}", "descricao": "d",
        "justificativa": "j", "categoria": "Interface", "referencia": "r"})
    assert rec.status_code == 201
    com = requests.post(f"{API_URL}/recomendacoes/{rec.json()['id']}/comentarios",
                        json={"texto": "comentário alvo"}, headers=bearer(user1_token), timeout=TIMEOUT)
    assert com.status_code == 200
    return com.json()


def _denuncias(admin_token, target_id):
    r = requests.get(f"{API_URL}/admin/reports", headers=bearer(admin_token), timeout=TIMEOUT)
    assert r.status_code == 200
    return [d for d in r.json() if d["targetId"] == target_id]


def test_ct09_ciclo_de_vida_da_denuncia(user1_token, admin_token, comentario):
    # Passo 1 — usuário comum denuncia o comentário
    r = requests.post(f"{API_URL}/reports", headers=bearer(user1_token), timeout=TIMEOUT, json={
        "targetId": comentario["id"], "type": "COMMENT",
        "reason": "INAPPROPRIATE",  # o enum do backend não tem "OFENSIVO" (doc)
        "description": "Comentário desrespeitoso"})
    assert r.status_code == 201

    # Passo 2 — aparece na fila do admin como PENDING
    [denuncia] = _denuncias(admin_token, comentario["id"])
    assert denuncia["status"] == "PENDING"
    assert denuncia["type"] == "COMMENT"
    assert denuncia["description"] == "Comentário desrespeitoso"

    # Passo 3 — admin resolve
    r = requests.patch(f"{API_URL}/admin/reports/{denuncia['id']}/status",
                       json={"status": "RESOLVED"}, headers=bearer(admin_token), timeout=TIMEOUT)
    assert r.status_code == 200

    # Passo 4 — estado final persistido e auditado
    [denuncia] = _denuncias(admin_token, comentario["id"])
    assert denuncia["status"] == "RESOLVED"
    logs = requests.get(f"{API_URL}/audit/logs", headers=bearer(admin_token), timeout=TIMEOUT).json()
    assert any(e["event"] == "REPORT_STATUS_UPDATED"
               and json.loads(e["details"])["reportId"] == denuncia["id"]
               and json.loads(e["details"])["newStatus"] == "RESOLVED"
               for e in logs)


def test_usuario_comum_nao_pode_moderar_denuncia(user1_token):
    """RF-10 / RF-07 (novo, cenário de erro): USER não altera status de denúncia."""
    r = requests.patch(f"{API_URL}/admin/reports/{uuid.uuid4()}/status",
                       json={"status": "RESOLVED"}, headers=bearer(user1_token), timeout=TIMEOUT)

    assert r.status_code == 403
