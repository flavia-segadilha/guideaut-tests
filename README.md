# Karajá: GuideAut — Suíte de testes funcionais automatizados
Responsáveis: 
Ana Flavia de Castro Segadilha da Silva
Luiz Fernando Borges Brito
Paulo Victor Souto de Andrade

Testes de **API** (pytest + requests) e de **interface** (Playwright) do GuideAut, rastreados aos casos de teste manuais do *Documento de Teste de Uso do Sistema*.

| Suíte | Ferramenta | Conteúdo |
|---|---|---|
| API | pytest + requests | 28 testes, 17 endpoints: autenticação, cadastro, perfil, gestão de usuários, auditoria, recomendações/avaliações, denúncias, Persona. Cada teste verifica status **e** corpo; há 15 cenários de erro (negativos) |
| UI | Playwright (Chromium) | 10 testes em 5 fluxos críticos: login, cadastro, controle de acesso por papel, logout e acessibilidade |

A tabela que liga cada teste ao caso manual ou ao requisito está em **[RASTREABILIDADE.md](RASTREABILIDADE.md)**.

---

## 1. Pré-requisitos

| Ferramenta | Versão | Para quê | Como conferir |
|---|---|---|---|
| Python | 3.10 ou superior | rodar as suítes | `python --version` |
| JDK | 21 | compilar e subir o backend | `java -version` |
| Node.js | 18 ou superior (com npm) | subir o frontend (só para a suíte de UI) | `node --version` |
| Internet | — | na primeira execução: dependências do Maven, npm, pip e o Chromium do Playwright | — |

As portas **8080** (backend) e **5173** (frontend) precisam estar livres.

## 2. Estrutura de pastas esperada

Coloque esta pasta ao lado dos dois repositórios do sistema:

```
qualquer-pasta/
├── guideaut-backend/     ← repositório do backend (Spring Boot)
├── guideaut-frontend/    ← repositório do frontend (React + Vite)
└── guideaut-tests/            ← esta suíte
```

Outros nomes ou locais funcionam com `--backend CAMINHO --frontend CAMINHO` (ver seção 4).

> Importante para reprodução: o backend deve incluir as correções de tratamento
> HTTP usadas na execução final, especialmente respostas `401`, `400` e `409`,
> o ajuste da biografia no perfil e o filtro JWT sem transação global. Use o
> commit corrigido do repositório do backend listado pelo grupo. O clone do
> backend usado nesta entrega não deve ser o commit original sem essas correções.

## 3. Instalação (uma vez)

Dentro de `guideaut-tests`:

**Windows (PowerShell)**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m playwright install chromium
```
> Se o PowerShell bloquear o `Activate.ps1`, rode antes
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, ou use `.venv\Scripts\activate.bat` no `cmd`.

## 4. Execução

Com o ambiente virtual ativado, dentro de `guideaut-tests`:

| O que rodar | Comando |
|---|---|
| **As duas suítes** (sobe backend e frontend, roda tudo e derruba no fim) | `python scripts/run_suite.py` |
| Só a suíte de **API** (sobe só o backend) | `python scripts/run_suite.py --suite api` |
| Só a suíte de **UI** (sobe backend e frontend) | `python scripts/run_suite.py --suite ui` |
| Repositórios em outro lugar | `python scripts/run_suite.py --backend C:\caminho\backend --frontend C:\caminho\frontend` |

O que o script faz, em ordem:
1. Compila o backend (`mvnw -DskipTests package`) e sobe o `.jar` com o perfil `dev`: banco **H2 em memória** + usuários do `DataInitializer`. Gera um `JWT_SECRET` de teste na hora; nada é lido do `.env` do repositório.
2. Faz `npm install` no frontend (se ainda não houver `node_modules`) e sobe o Vite na porta 5173 com `VITE_API_BASE_URL=http://localhost:8080`. Essa variável tem prioridade sobre o `.env` do frontend, que aponta para um túnel ngrok temporário.
3. Espera cada serviço responder (espera ativa, sem tempo fixo), roda o pytest e gera os relatórios.
4. Encerra backend e frontend, mesmo se algo falhar.

Como o H2 começa vazio a cada subida e os testes criam os próprios dados (e-mails únicos, recomendações e usuários descartáveis), **cada execução parte do mesmo estado e o resultado se repete.**

## 5. Relatórios (evidência de execução)

Ficam em `reports/`:

| Arquivo | Conteúdo |
|---|---|
| `api-report.html`, `ui-report.html` | Relatório HTML do pytest-html com o resultado de cada teste. O de UI traz a **captura de tela final de cada teste** |
| `api-junit.xml`, `ui-junit.xml` | JUnit XML (para CI ou outras ferramentas) |
| `api-execucao.log`, `ui-execucao.log` | Saída completa do pytest em modo verboso |
| `backend.log`, `frontend.log` | Logs do sistema durante a execução |

## 6. Resultado esperado

Os testes marcados com **xfail** documentam defeitos conhecidos e **não** fazem a suíte falhar:

| Teste | Defeito |
|---|---|
| `test_ct17_persona_com_campos_obrigatorios_em_branco_retorna_400` | **BUG-001**: a API aceita Persona vazia (201 em vez de 400) |
| `test_ui_ct04_cadastro_email_duplicado_informa_email_ja_cadastrado` | **BUG-002**: com e-mail duplicado, a tela mostra "Erro ao criar conta" em vez de "Este e-mail já está cadastrado" |

O relatório final foi gerado pela execução completa de
`python scripts/run_suite.py`:

- **API:** 27 aprovados e 1 xfail (BUG-001), sem falhas.
- **UI:** 9 aprovados e 1 xfail (BUG-002), sem falhas.

Os arquivos HTML e JUnit XML correspondentes estão em `reports/`. Os testes
marcados com xfail são defeitos conhecidos documentados acima e não contam como
falhas inesperadas da execução.

## 7. Extras

Nenhum item extra está sendo declarado nesta entrega. Só liste um extra nesta
seção quando a evidência exigida estiver incluída no repositório; a parte
obrigatória deve estar executando primeiro.
