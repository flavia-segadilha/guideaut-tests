"""API — Recomendações e avaliações por estrelas (RF-09)."""

import json
import uuid

import pytest
import requests

from support import API_URL, TIMEOUT, bearer

pytestmark = pytest.mark.api


@pytest.fixture
def recomendacao(user1_token) -> dict:
    """Cria uma recomendação nova para cada teste (pré-condição dos CT-06/07/08)."""
    dados = {
        "titulo": f"Rec QA {uuid.uuid4().hex[:6]}",
        "descricao": "Usar ícones com rótulo textual.",
        "justificativa": "Reduz ambiguidade para usuários autistas.",
        "categoria": "Interface",
        "referencia": "ProAut",
    }
    r = requests.post(f"{API_URL}/recomendacoes", json=dados,
                      headers=bearer(user1_token), timeout=TIMEOUT)
    assert r.status_code == 201, f"pré-condição falhou: {r.status_code} {r.text}"
    return r.json()


def _avaliar(token, rec_id, nota):
    return requests.post(f"{API_URL}/recomendacoes/{rec_id}/avaliar", json={"nota": nota},
                         headers=bearer(token), timeout=TIMEOUT)


def _buscar(rec_id):
    r = requests.get(f"{API_URL}/recomendacoes/list-all", timeout=TIMEOUT)
    assert r.status_code == 200
    return next(x for x in r.json() if x["id"] == rec_id)


def test_listagem_publica_contem_recomendacao_criada(recomendacao):
    """RF-09 (novo): GET /recomendacoes/list-all é público e devolve a recomendação criada."""
    item = _buscar(recomendacao["id"])

    assert item["titulo"] == recomendacao["titulo"]
    assert item["somaNotas"] == 0 and item["totalAvaliacoes"] == 0


@pytest.mark.parametrize("nota", [1, 5], ids=["ct06_limite_inferior_1", "ct07_limite_superior_5"])
def test_ct06_ct07_avaliacao_nos_limites_validos(user1_token, admin_token, recomendacao, nota):
    r = _avaliar(user1_token, recomendacao["id"], nota)

    assert r.status_code == 200
    corpo = r.json()
    assert corpo["somaNotas"] == nota
    assert corpo["totalAvaliacoes"] == 1          # média = somaNotas / totalAvaliacoes = nota

    # registro automático de histórico da avaliação
    logs = requests.get(f"{API_URL}/audit/logs", headers=bearer(admin_token), timeout=TIMEOUT).json()
    assert any(e["event"] == "RECOMENDACAO_AVALIADA"
               and json.loads(e["details"])["recomendacaoId"] == recomendacao["id"]
               for e in logs)


@pytest.mark.parametrize("nota", [0, 6], ids=["ct08_A_nota_0", "ct08_B_nota_6"])
def test_ct08_avaliacao_fora_dos_limites_retorna_400(user1_token, recomendacao, nota):
    r = _avaliar(user1_token, recomendacao["id"], nota)

    assert r.status_code == 400
    assert r.json()["error"] == "Bad Request"
    # nada foi contabilizado
    item = _buscar(recomendacao["id"])
    assert item["somaNotas"] == 0 and item["totalAvaliacoes"] == 0


def test_reavaliacao_substitui_nota_anterior(user1_token, recomendacao):
    """RF-09 (novo): o mesmo usuário avaliando de novo não duplica a contagem."""
    _avaliar(user1_token, recomendacao["id"], 2)
    r = _avaliar(user1_token, recomendacao["id"], 4)

    assert r.status_code == 200
    assert r.json()["somaNotas"] == 4
    assert r.json()["totalAvaliacoes"] == 1


def test_avaliar_recomendacao_inexistente_retorna_404(user1_token):
    r = _avaliar(user1_token, "00000000-0000-0000-0000-000000000000", 3)

    assert r.status_code == 404
    assert r.json()["error"] == "Not Found"
