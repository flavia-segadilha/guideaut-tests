"""UI — fluxos críticos: autenticação, cadastro, controle de acesso por papel e logout.

Seletores usados: ids dos inputs (#email, #password...), papéis ARIA
(button/menuitem com nome acessível) e href dos links do menu. Nenhum
seletor depende de classes CSS ou da posição dos elementos.
"""

import re

import pytest
from playwright.sync_api import Page, expect

from support import ADMIN, USER1, WEB_URL, unique_email
from support_ui import login_ui

pytestmark = pytest.mark.ui

ADMIN_LINKS = ["/admin/users", "/admin/categories", "/admin/audit", "/admin/reports"]


def _tokens(page: Page):
    return page.evaluate("""() => [localStorage.getItem('guideaut_access_token'),
                                   localStorage.getItem('guideaut_refresh_token')]""")


# ----------------------------------------------------------- Fluxo 1: login (RF-01)

def test_ui_ct05_login_valido_redireciona_para_home(page: Page):
    login_ui(page, **ADMIN)

    expect(page.get_by_text("Login realizado com sucesso!")).to_be_visible()
    access, refresh = _tokens(page)
    assert access and refresh


def test_ui_ct11_login_senha_incorreta_exibe_erro_generico(page: Page):
    page.goto("/login")
    page.locator("#email").fill(ADMIN["email"])
    page.locator("#password").fill("senhaErrada999")
    with page.expect_response("**/auth/login") as resp:
        page.locator("form").filter(has=page.locator("#email")).get_by_role("button", name="Entrar").click()

    assert resp.value.status == 401
    expect(page.get_by_text("Credenciais inválidas")).to_be_visible()
    expect(page).to_have_url(f"{WEB_URL}/login")
    assert _tokens(page) == [None, None]


# ----------------------------------------------------------- Fluxo 2: cadastro (RF-02)

def _preencher_cadastro(page: Page, nome, email, senha):
    page.goto("/signup")
    page.locator("#name").fill(nome)
    page.locator("#email").fill(email)
    page.locator("#password").fill(senha)
    page.locator("#confirmPassword").fill(senha)


def test_ui_ct01_cadastro_valido_e_login_com_a_nova_conta(page: Page):
    email = unique_email("anaclara")
    _preencher_cadastro(page, "Ana Clara Souza", email, "SenhaForte#2026")
    page.get_by_role("button", name="Cadastrar").click()

    expect(page.get_by_text("Conta criada com sucesso!")).to_be_visible()
    expect(page).to_have_url(f"{WEB_URL}/login")
    login_ui(page, email, "SenhaForte#2026")  # a conta criada funciona de ponta a ponta


def test_ui_ct02_cadastro_com_senha_de_5_caracteres_e_bloqueado(page: Page):
    pedidos = []
    page.on("request", lambda r: pedidos.append(r) if r.url.endswith("/users") else None)

    _preencher_cadastro(page, "Carlos Alberto", unique_email("carlos"), "12345")
    page.get_by_role("button", name="Cadastrar").click()

    senha = page.locator("#password")
    expect(senha).to_have_js_property("validity.tooShort", True)  # validação nativa minLength=6
    expect(page).to_have_url(f"{WEB_URL}/signup")
    assert pedidos == [], "o formulário não deve chegar a chamar POST /users"


@pytest.mark.xfail(reason="BUG-002: e-mail duplicado mostra 'Erro ao criar conta' genérico; "
                          "o tratamento procura 'already registered' na mensagem do axios",
                   strict=True)
def test_ui_ct04_cadastro_email_duplicado_informa_email_ja_cadastrado(page: Page):
    _preencher_cadastro(page, "Novo Administrador", ADMIN["email"], "senha123456")
    with page.expect_response("**/users") as resp:
        page.get_by_role("button", name="Cadastrar").click()

    assert resp.value.status == 409
    expect(page).to_have_url(f"{WEB_URL}/signup")
    expect(page.get_by_text("Este e-mail já está cadastrado")).to_be_visible(timeout=5_000)


# ----------------------------------------------------------- Fluxo 3: RBAC (RF-04 / RF-07)

def test_ui_ct16_menu_de_usuario_comum_oculta_itens_admin(page: Page):
    login_ui(page, **USER1)

    expect(page.locator('a[href="/recommendations"]')).to_be_visible()  # item comum visível
    for href in ADMIN_LINKS:
        expect(page.locator(f'a[href="{href}"]')).to_have_count(0)


def test_ui_ct16_menu_de_admin_exibe_itens_admin(page: Page):
    login_ui(page, **ADMIN)

    for href in ADMIN_LINKS:
        expect(page.locator(f'a[href="{href}"]')).to_be_visible()


def test_ui_ct10_usuario_comum_em_rota_admin_vai_para_forbidden(page: Page):
    login_ui(page, **USER1)
    page.goto("/admin/users")

    expect(page).to_have_url(f"{WEB_URL}/forbidden")
    expect(page.get_by_text("403", exact=False).first).to_be_visible()


# ----------------------------------------------------------- Fluxo 4: logout (RF-01)

def test_ui_ct14_logout_remove_tokens_e_barra_rota_restrita(page: Page):
    login_ui(page, **ADMIN)

    page.get_by_role("button", name="Perfil").click()
    page.get_by_role("menuitem", name="Sair").click()

    expect(page.get_by_role("button", name="Entrar")).to_be_visible()
    assert _tokens(page) == [None, None]
    page.goto("/admin/users")
    expect(page).to_have_url(f"{WEB_URL}/login")


# ----------------------------------------------------------- Fluxo 5: acessibilidade (RF-03)

def test_ui_ct15_preferencias_de_acessibilidade_persistem_apos_relogin(page: Page):
    html = page.locator("html")
    login_ui(page, **USER1)
    page.goto("/settings/accessibility")

    page.get_by_label("Escuro").click()
    page.get_by_label("Grande").click()
    expect(html).to_have_class(re.compile(r"\bdark\b"))           # aplicado na hora
    expect(html).to_have_class(re.compile(r"\bfont-size-lg\b"))

    page.get_by_role("button", name="Perfil").click()
    page.get_by_role("menuitem", name="Sair").click()
    expect(page.get_by_role("button", name="Entrar")).to_be_visible()
    login_ui(page, **USER1)

    expect(html).to_have_class(re.compile(r"\bdark\b"))           # recuperado sem nova escolha
    expect(html).to_have_class(re.compile(r"\bfont-size-lg\b"))
