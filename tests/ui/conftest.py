"""Fixtures da suíte de UI (Playwright).

- Cada teste recebe um contexto de navegador novo (sem cookies/localStorage
  de outro teste), então os testes são independentes entre si.
- Idioma fixado em pt-BR para que os textos verificados sejam estáveis.
- Ao fim de cada teste uma captura de tela é anexada ao relatório HTML.
"""

import base64

import pytest
from playwright.sync_api import Page, expect

from support import WEB_URL

expect.set_options(timeout=10_000)  # espera ativa por asserção (sem sleeps fixos)


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {**browser_context_args, "base_url": WEB_URL, "locale": "pt-BR",
            "viewport": {"width": 1366, "height": 900}}


@pytest.fixture
def page(page: Page) -> Page:
    # garante pt-BR mesmo que o navegador tenha outro idioma salvo
    page.add_init_script("window.localStorage.setItem('guideaut-language', 'pt-BR')")
    return page


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or "page" not in item.funcargs:
        return
    try:
        png = item.funcargs["page"].screenshot(full_page=True)
    except Exception:
        return
    html = item.config.pluginmanager.getplugin("html")
    if html is None:
        return
    extras = getattr(report, "extras", [])
    extras.append(html.extras.png(base64.b64encode(png).decode(), name="tela final"))
    report.extras = extras
