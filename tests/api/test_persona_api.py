"""API — Artefatos ProAut: Persona Autista (RF-12)."""

import uuid

import pytest
import requests

from support import API_URL, TIMEOUT, bearer

pytestmark = pytest.mark.api

LISTAS = ["interaction", "cognition", "communication", "behavior", "stressfulActivities",
          "calmingActivities", "stereotypes", "softwareAspects", "socialAspects"]


def test_ct13_criacao_de_persona_completa(user1_token):
    payload = {
        "name": "Lucas Gabriel", "age": 9, "gender": "MALE", "language": "VERBAL",
        "supportLevel": "LEVEL_1", "model": "default",
        "about": "Gosta de jogos de quebra-cabeça e padrões geométricos.",
        "cognition": ["Boa memória visual"], "behavior": ["Rotinas rígidas"],
        "communication": ["Comunicação verbal direta"],
        "interaction": ["Prefere atividades individuais"],
        "stressfulActivities": [], "calmingActivities": [], "stereotypes": [],
        "softwareAspects": [], "socialAspects": [],
    }
    r = requests.post(f"{API_URL}/persona", json=payload, headers=bearer(user1_token), timeout=TIMEOUT)

    assert r.status_code == 201
    criada = r.json()
    uuid.UUID(criada["id"])  # ID único no formato UUID
    for campo in ("name", "age", "gender", "language", "supportLevel", "about"):
        assert criada[campo] == payload[campo]
    assert criada["cognition"] == ["Boa memória visual"]  # listas filhas associadas

    lida = requests.get(f"{API_URL}/persona/{criada['id']}", headers=bearer(user1_token), timeout=TIMEOUT)
    assert lida.status_code == 200
    assert lida.json()["name"] == "Lucas Gabriel"


@pytest.mark.xfail(reason="BUG-001: API aceita Persona com campos obrigatórios em branco (201 em vez de 400)",
                   strict=True)
def test_ct17_persona_com_campos_obrigatorios_em_branco_retorna_400(user1_token):
    """Payload exatamente como o formulário envia quando nada é preenchido."""
    vazio = {"name": "", "age": 0, "gender": "prefer-not-to-say", "language": "nonverbal",
             "supportLevel": "3", "model": "", "about": "", **{k: [] for k in LISTAS}}
    r = requests.post(f"{API_URL}/persona", json=vazio, headers=bearer(user1_token), timeout=TIMEOUT)

    assert r.status_code == 400


def test_persona_sem_autenticacao_e_negada():
    """RF-07 (novo, cenário de erro): artefatos exigem login."""
    r = requests.post(f"{API_URL}/persona", json={"name": "x"}, timeout=TIMEOUT)

    assert r.status_code in (401, 403)
