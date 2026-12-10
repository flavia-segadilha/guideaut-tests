"""Sobe o GuideAut localmente, executa as suítes e gera os relatórios.

Uso (a partir da pasta guideaut-tests):

    python scripts/run_suite.py                # sobe tudo e roda API + UI
    python scripts/run_suite.py --suite api    # só a suíte de API
    python scripts/run_suite.py --suite ui     # só a suíte de UI
    python scripts/run_suite.py --no-start     # usa um sistema que já está no ar

Por padrão espera encontrar os repositórios ao lado desta pasta:

    ../guideaut-backend    (Spring Boot)
    ../guideaut-frontend   (React + Vite)

Caminhos diferentes: --backend CAMINHO --frontend CAMINHO.

O backend sobe com o perfil "dev" (H2 em memória + seed do DataInitializer),
então cada execução começa do mesmo estado — o resultado é reproduzível.
Relatórios: reports/<suite>-report.html, reports/<suite>-junit.xml e
reports/<suite>-execucao.log.
"""

import argparse
import os
import secrets
import shutil
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
IS_WIN = os.name == "nt"
API_URL = os.environ.get("GUIDEAUT_API_URL", "http://localhost:8080")
WEB_URL = os.environ.get("GUIDEAUT_WEB_URL", "http://localhost:5173")


def log(msg):
    print(f"[run_suite] {msg}", flush=True)


def esperar(url, nome, processo, limite_s):
    """Espera ativa: tenta a URL até responder ou o processo morrer."""
    inicio = time.time()
    while time.time() - inicio < limite_s:
        if processo is not None and processo.poll() is not None:
            sys.exit(f"{nome} encerrou antes de ficar pronto (código {processo.returncode}). "
                     f"Veja reports/{nome}.log")
        try:
            with urllib.request.urlopen(url, timeout=3):
                log(f"{nome} pronto em {url} ({time.time() - inicio:.0f}s)")
                return
        except Exception:
            time.sleep(1)
    sys.exit(f"{nome} não respondeu em {limite_s}s ({url}). Veja reports/{nome}.log")


def iniciar(cmd, cwd, env, nome):
    saida = open(REPORTS / f"{nome}.log", "w", encoding="utf-8")
    log(f"iniciando {nome}: {' '.join(cmd)}")
    kwargs = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if IS_WIN else {"start_new_session": True}
    return subprocess.Popen(cmd, cwd=cwd, env=env, stdout=saida, stderr=subprocess.STDOUT, **kwargs)


def parar(proc):
    if proc is None or proc.poll() is not None:
        return
    if IS_WIN:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
    else:
        os.killpg(proc.pid, signal.SIGTERM)
    try:
        proc.wait(timeout=20)
    except subprocess.TimeoutExpired:
        proc.kill()


def run(cmd, cwd):
    log(f"$ {' '.join(cmd)}  (em {cwd})")
    subprocess.run(cmd, cwd=cwd, check=True)


def subir_backend(pasta: Path):
    mvnw = pasta / ("mvnw.cmd" if IS_WIN else "mvnw")
    if not IS_WIN:
        mvnw.chmod(0o755)
    run([str(mvnw), "-B", "-q", "-DskipTests", "package"], pasta)
    jar = next(p for p in (pasta / "target").glob("*.jar") if not p.name.endswith("plain.jar"))
    env = {**os.environ,
           "SPRING_PROFILES_ACTIVE": "dev",
           # segredos de teste gerados na hora; nada é lido do .env do repositório
           "JWT_SECRET": os.environ.get("JWT_SECRET", secrets.token_hex(32)),
           "MAIL_PASSWORD": os.environ.get("MAIL_PASSWORD", "nao-usado-nos-testes")}
    proc = iniciar(["java", "-jar", str(jar)], pasta, env, "backend")
    esperar(f"{API_URL}/v3/api-docs", "backend", proc, 180)
    return proc


def subir_frontend(pasta: Path):
    npm = "npm.cmd" if IS_WIN else "npm"
    if not (pasta / "node_modules").exists():
        run([npm, "install", "--no-audit", "--no-fund"], pasta)
    # a variável de ambiente tem prioridade sobre o .env do frontend (que aponta p/ ngrok)
    env = {**os.environ, "VITE_API_BASE_URL": API_URL}
    proc = iniciar([npm, "run", "dev", "--", "--port", "5173", "--strictPort", "--host", "localhost"],
                   pasta, env, "frontend")
    esperar(WEB_URL, "frontend", proc, 120)
    return proc


def pytest_suite(suite):
    REPORTS.mkdir(exist_ok=True)
    cmd = [sys.executable, "-m", "pytest", f"tests/{suite}", "-v",
           f"--junitxml=reports/{suite}-junit.xml",
           f"--html=reports/{suite}-report.html", "--self-contained-html"]
    log(f"executando suíte {suite.upper()}")
    with open(REPORTS / f"{suite}-execucao.log", "w", encoding="utf-8") as saida:
        proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace")
        for linha in proc.stdout:
            print(linha, end="")
            saida.write(linha)
        return proc.wait()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--suite", choices=["api", "ui", "all"], default="all")
    ap.add_argument("--backend", type=Path, default=ROOT.parent / "guideaut-backend")
    ap.add_argument("--frontend", type=Path, default=ROOT.parent / "guideaut-frontend")
    ap.add_argument("--no-start", action="store_true", help="não sobe o sistema (já está rodando)")
    args = ap.parse_args()

    REPORTS.mkdir(exist_ok=True)
    suites = ["api", "ui"] if args.suite == "all" else [args.suite]
    processos = []
    try:
        if not args.no_start:
            for nome, pasta in (("backend", args.backend), ("frontend", args.frontend)):
                if nome == "frontend" and "ui" not in suites:
                    continue
                if not pasta.is_dir():
                    sys.exit(f"Pasta do {nome} não encontrada: {pasta}. Use --{nome} CAMINHO.")
            for ferramenta in ["java"] + (["npm"] if "ui" in suites else []):
                if shutil.which(ferramenta) is None:
                    sys.exit(f"'{ferramenta}' não encontrado no PATH (ver Pré-requisitos no README).")
            processos.append(subir_backend(args.backend.resolve()))
            if "ui" in suites:
                processos.append(subir_frontend(args.frontend.resolve()))
        codigos = {s: pytest_suite(s) for s in suites}
    finally:
        for p in reversed(processos):
            parar(p)

    log("resumo: " + ", ".join(f"{s}={'OK' if c == 0 else f'FALHOU (código {c})'}" for s, c in codigos.items()))
    log(f"relatórios em {REPORTS}")
    sys.exit(max(codigos.values()))


if __name__ == "__main__":
    main()
