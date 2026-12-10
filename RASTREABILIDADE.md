# Matriz de rastreabilidade: teste automatizado → caso manual / requisito

Referência: *Documento de Teste de Uso do Sistema — GuideAut* (CT-01 a CT-20, RF-01 a RF-12, NF-02).
Linhas marcadas **(novo)** não têm caso manual equivalente e rastreiam direto para o requisito.
Os caminhos são relativos a `tests/`.

## Suíte de API (pytest + requests)

| # | Teste automatizado | Caso manual | Requisito | Endpoint | Tipo | Resultado esperado verificado |
|---|---|---|---|---|---|---|
| A01 | `api/test_users_api.py::test_ct01_cadastro_com_dados_validos` | CT-01 | RF-02 | `POST /users` | positivo | 201; corpo com e-mail, nome, `roles=["USER"]`, `status=ACTIVE`, sem senha; a nova conta faz login |
| A02 | `api/test_users_api.py::test_ct02_cadastro_senha_abaixo_do_minimo_retorna_400` | CT-02 | RF-02 | `POST /users` | negativo (AVL) | 400 `Bad Request` com senha de 5 caracteres; nenhum usuário criado |
| A03 | `api/test_users_api.py::test_ct03_cadastro_senha_no_limite_exato_minimo` | CT-03 | RF-02 | `POST /users` | positivo (AVL) | 201 com senha de 6 caracteres |
| A04 | `api/test_users_api.py::test_ct04_cadastro_email_duplicado_retorna_409_sem_alterar_original` | CT-04 | RF-02 | `POST /users` | negativo | 409 `Conflict`; senha do admin original continua valendo |
| A05 | `api/test_auth_api.py::test_ct05_r1_login_valido_emite_tokens_jwt` | CT-05 (R1) | RF-01 | `POST /auth/login`, `GET /me` | positivo | 200; `accessToken` JWT + `refreshToken`; `/me` devolve e-mail e papel ADMIN |
| A06 | `api/test_users_api.py::test_ct19_bloqueio_e_reativacao_afetam_login` | CT-19, CT-05 (R2) | RF-06, RF-01 | `PATCH /admin/users/{id}/status`, `POST /auth/login` | estado | BLOCKED → login negado (403¹) → ACTIVE → login aceito |
| A07 | `api/test_users_api.py::test_ct05_r3_conta_pending_nao_autentica` | CT-05 (R3) | RF-01 | `POST /auth/login` | negativo | Conta PENDING → 403¹, sem tokens |
| A08 | `api/test_auth_api.py::test_ct11_login_senha_incorreta_retorna_401_e_audita` | CT-11 | RF-01, NF-02, RF-08 | `POST /auth/login`, `GET /audit/logs` | negativo | 401 sem tokens nem stack trace; evento `LOGIN_FAILED` auditado |
| A09 | `api/test_auth_api.py::test_login_email_inexistente_retorna_401_igual_senha_errada` | **(novo)** | NF-02 | `POST /auth/login` | negativo | E-mail inexistente e senha errada dão a mesma resposta (anti-enumeração) |
| A10 | `api/test_auth_api.py::test_rota_privada_sem_token_e_negada` | **(novo)** | RF-07 | `GET /me` | negativo | Sem JWT → 401/403, sem dados |
| A11 | `api/test_auth_api.py::test_ct10_usuario_comum_recebe_403_em_rotas_admin` | CT-10 (RP-02) | RF-07 | `GET /admin/users`, `/audit/logs`, `/admin/reports` | negativo | USER → 403 nas três rotas |
| A12 | `api/test_auth_api.py::test_ct10_admin_acessa_listagem_paginada` | CT-10 (contraprova) | RF-06, RF-07 | `GET /admin/users` | positivo | ADMIN → 200, página contém usuários do seed |
| A13 | `api/test_users_api.py::test_ct12_biografia_com_500_caracteres` | CT-12 | RF-11 | `PATCH /users/me`, `GET /me` | positivo (AVL) | 200; bio de 500 caracteres gravada e devolvida integralmente |
| A14 | `api/test_users_api.py::test_ct18_reset_de_senha_pelo_admin` | CT-18 | RF-06, RF-08 | `POST /admin/users/{id}/reset-password` | positivo | 204²; senha antiga deixa de valer; evento `ADMIN_RESET_USER_PASSWORD` com ator e alvo |
| A15 | `api/test_users_api.py::test_ct20_auditoria_registra_bloqueio_pelo_admin` | CT-20 | RF-08 | `GET /audit/logs` | positivo | Evento com timestamp, ator, ação, alvo e severidade³; DELETE/PUT/PATCH no log → 404/405 (imutável) |
| A16 | `api/test_users_api.py::test_alterar_status_de_usuario_inexistente_retorna_404` | **(novo)** | RF-06 | `PATCH /admin/users/{id}/status` | negativo | 404 `Not Found` |
| A17 | `api/test_recomendacoes_api.py::test_listagem_publica_contem_recomendacao_criada` | **(novo)** | RF-09 | `GET /recomendacoes/list-all` | positivo | Listagem pública contém a recomendação criada, sem notas |
| A18 | `api/test_recomendacoes_api.py::test_ct06_ct07_avaliacao_nos_limites_validos[ct06_limite_inferior_1]` | CT-06 | RF-09 | `POST /recomendacoes/{id}/avaliar` | positivo (AVL) | 200; `somaNotas=1`, `totalAvaliacoes=1`; evento `RECOMENDACAO_AVALIADA` |
| A19 | `api/test_recomendacoes_api.py::test_ct06_ct07_avaliacao_nos_limites_validos[ct07_limite_superior_5]` | CT-07 | RF-09 | `POST /recomendacoes/{id}/avaliar` | positivo (AVL) | 200; `somaNotas=5`, `totalAvaliacoes=1`; evento auditado |
| A20 | `api/test_recomendacoes_api.py::test_ct08_avaliacao_fora_dos_limites_retorna_400[ct08_A_nota_0]` | CT-08 (A) | RF-09 | `POST /recomendacoes/{id}/avaliar` | negativo (AVL) | 400; nada contabilizado |
| A21 | `api/test_recomendacoes_api.py::test_ct08_avaliacao_fora_dos_limites_retorna_400[ct08_B_nota_6]` | CT-08 (B) | RF-09 | `POST /recomendacoes/{id}/avaliar` | negativo (AVL) | 400; nada contabilizado |
| A22 | `api/test_recomendacoes_api.py::test_reavaliacao_substitui_nota_anterior` | **(novo)** | RF-09 | `POST /recomendacoes/{id}/avaliar` | positivo | Segunda avaliação do mesmo usuário substitui a primeira (total continua 1) |
| A23 | `api/test_recomendacoes_api.py::test_avaliar_recomendacao_inexistente_retorna_404` | **(novo)** | RF-09 | `POST /recomendacoes/{id}/avaliar` | negativo | 404 |
| A24 | `api/test_reports_api.py::test_ct09_ciclo_de_vida_da_denuncia` | CT-09 | RF-10, RF-08 | `POST /reports`, `GET /admin/reports`, `PATCH /admin/reports/{id}/status` | estado | 201 → PENDING na fila → 200 → RESOLVED persistido; `REPORT_STATUS_UPDATED` auditado⁴ |
| A25 | `api/test_reports_api.py::test_usuario_comum_nao_pode_moderar_denuncia` | **(novo)** | RF-10, RF-07 | `PATCH /admin/reports/{id}/status` | negativo | USER → 403 |
| A26 | `api/test_persona_api.py::test_ct13_criacao_de_persona_completa` | CT-13 | RF-12 | `POST /persona`, `GET /persona/{id}` | positivo | 201; ID UUID; campos e listas filhas persistidos e relidos |
| A27 | `api/test_persona_api.py::test_ct17_persona_com_campos_obrigatorios_em_branco_retorna_400` | CT-17 | RF-12 | `POST /persona` | negativo | Espera 400. **xfail estrito: BUG-001** (a API responde 201) |
| A28 | `api/test_persona_api.py::test_persona_sem_autenticacao_e_negada` | **(novo)** | RF-07 | `POST /persona` | negativo | Sem JWT → 401/403 |

## Suíte de UI (Playwright)

| # | Teste automatizado | Fluxo crítico | Caso manual | Requisito | Tipo | Resultado esperado verificado |
|---|---|---|---|---|---|---|
| U01 | `ui/test_fluxos_ui.py::test_ui_ct05_login_valido_redireciona_para_home` | Login | CT-05 (R1) | RF-01 | positivo | Redireciona para `/`; toast de sucesso; tokens no `localStorage` |
| U02 | `ui/test_fluxos_ui.py::test_ui_ct11_login_senha_incorreta_exibe_erro_generico` | Login | CT-11 | RF-01, NF-02 | negativo | Resposta 401; toast "Credenciais inválidas"; continua em `/login`; sem tokens |
| U03 | `ui/test_fluxos_ui.py::test_ui_ct01_cadastro_valido_e_login_com_a_nova_conta` | Cadastro | CT-01 | RF-02 | positivo | Toast "Conta criada com sucesso!"; vai para `/login`; a nova conta faz login |
| U04 | `ui/test_fluxos_ui.py::test_ui_ct02_cadastro_com_senha_de_5_caracteres_e_bloqueado` | Cadastro | CT-02 | RF-02 | negativo (AVL) | Validação bloqueia o envio (`tooShort`); nenhuma chamada a `POST /users` |
| U05 | `ui/test_fluxos_ui.py::test_ui_ct04_cadastro_email_duplicado_informa_email_ja_cadastrado` | Cadastro | CT-04 | RF-02 | negativo | Espera "Este e-mail já está cadastrado". **xfail estrito: BUG-002** (mostra "Erro ao criar conta") |
| U06 | `ui/test_fluxos_ui.py::test_ui_ct16_menu_de_usuario_comum_oculta_itens_admin` | Controle de acesso | CT-16 | RF-04, RF-07 | negativo | USER não vê os 4 links administrativos |
| U07 | `ui/test_fluxos_ui.py::test_ui_ct16_menu_de_admin_exibe_itens_admin` | Controle de acesso | CT-16 (linha ADMIN) | RF-04 | positivo | ADMIN vê os 4 links administrativos |
| U08 | `ui/test_fluxos_ui.py::test_ui_ct10_usuario_comum_em_rota_admin_vai_para_forbidden` | Controle de acesso | CT-10 (RP-02) | RF-07 | negativo | URL `/admin/users` → `/forbidden` (403) |
| U09 | `ui/test_fluxos_ui.py::test_ui_ct14_logout_remove_tokens_e_barra_rota_restrita` | Logout | CT-14 | RF-01 | estado | Tokens removidos; botão "Entrar" volta; rota admin redireciona para `/login`⁵ |
| U10 | `ui/test_fluxos_ui.py::test_ui_ct15_preferencias_de_acessibilidade_persistem_apos_relogin` | Acessibilidade | CT-15 | RF-03, NF-05 | positivo | Tema escuro e fonte grande aplicados na hora (classes `dark` e `font-size-lg` no `<html>`) e mantidos após logout + login⁶ |

## Cobertura dos casos manuais

| CT | Automatizado em | | CT | Automatizado em |
|---|---|---|---|---|
| CT-01 | A01, U03 | | CT-11 | A08, U02 |
| CT-02 | A02, U04 | | CT-12 | A13 |
| CT-03 | A03 | | CT-13 | A26 |
| CT-04 | A04, U05 | | CT-14 | U09 |
| CT-05 | A05, A06, A07, U01 | | CT-15 | U10 |
| CT-06 | A18 | | CT-16 | U06, U07 |
| CT-07 | A19 | | CT-17 | A27 |
| CT-08 | A20, A21 | | CT-18 | A14 |
| CT-09 | A24 | | CT-19 | A06 |
| CT-10 | A11, A12, U08 | | CT-20 | A15 |