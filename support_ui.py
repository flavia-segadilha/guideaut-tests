"""Ações reutilizáveis da suíte de UI."""

from playwright.sync_api import Page, expect

from support import WEB_URL


def login_ui(page: Page, email: str, password: str) -> None:
    """Faz login pela tela /login e espera o redirecionamento para a home."""
    page.goto("/login")
    page.locator("#email").fill(email)
    page.locator("#password").fill(password)
    page.locator("form").filter(has=page.locator("#email")).get_by_role("button", name="Entrar").click()
    expect(page).to_have_url(f"{WEB_URL}/")
    expect(page.get_by_role("button", name="Perfil")).to_be_visible()
