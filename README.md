# DEVBUILDER

Plataforma modular para criar, testar, depurar, aprimorar e automatizar aplicativos com IA.

## Stack escolhida

- Frontend: Next.js 14, React, TypeScript, TailwindCSS e shadcn/ui.
- Backend: FastAPI, Python e Pydantic.
- Banco/cache: PostgreSQL e Redis.
- IA: Gateway OpenAI-compatible com DeepSeek como provedor primario e fallback configuravel.
- Infra: Docker Compose, sandbox Docker isolado e GitHub Actions.

Para o MVP, a arquitetura e um monolito modular: menos custo operacional, menos superficie de deploy e fronteiras internas claras para evoluir futuramente para servicos separados.

## Primeiros modulos entregues

- Estrutura de pastas do monorepo.
- API backend com healthcheck e endpoint de chat via orquestrador de IA.
- Integracao DeepSeek usando endpoint compativel com OpenAI.
- Fallback automatico entre provedores.
- Timeout, retry simples, budget de custo/tokens e tratamento explicito de erro.
- Sandbox basica via Docker com limites de CPU, memoria, rede desabilitada e timeout.
- Documentacao de fluxo de depuracao automatica e motor de automacao.

## Rodando localmente

1. Copie os arquivos de ambiente:

```powershell
Copy-Item .env.example .env
Copy-Item backend\.env.example backend\.env
```

2. Configure as chaves:

```env
DEEPSEEK_API_KEY=...
OPENAI_API_KEY=...
```

Opcional para desenvolvimento sem custo de IA:

```env
AI_MOCK_MODE=true
```

Nesse modo, `/api/v1/ai/chat` responde localmente e nao chama DeepSeek/OpenAI.

Se for rodar a API via `docker compose` e usar a sandbox, configure `SANDBOX_HOST_WORKDIR`
com o caminho absoluto da pasta `sandbox/workdir` no host.

3. Suba infraestrutura e backend:

```powershell
docker compose up --build
```

O backend agora cria o banco automaticamente (se nao existir) e aplica migracoes leves de compatibilidade no startup.

4. Teste a API:

```powershell
Invoke-RestMethod http://localhost:8000/health
```

## Endpoints iniciais

- `GET /health`: status da API.
- `POST /api/v1/auth/register`: cria usuario e retorna token.
- `POST /api/v1/auth/login`: autentica e retorna token.
- `POST /api/v1/auth/refresh`: renova access token usando refresh token em cookie httpOnly.
- `POST /api/v1/auth/logout`: encerra sessao e remove refresh cookie.
- `GET /api/v1/auth/me`: usuario autenticado.
- `POST /api/v1/projects`: cria projeto.
- `GET /api/v1/projects`: lista projetos acessiveis.
- `GET /api/v1/projects/{project_id}/members`: lista membros do projeto.
- `POST /api/v1/projects/{project_id}/members`: adiciona ou atualiza membro (somente owner).
- `PATCH /api/v1/projects/{project_id}/members/{member_user_id}`: altera papel do membro (somente owner).
- `DELETE /api/v1/projects/{project_id}/members/{member_user_id}`: remove membro (somente owner).
- `POST /api/v1/ai/chat`: chamada ao orquestrador de IA.
- `GET /api/v1/ai/runs`: historico IA filtravel por projeto.
- `GET /api/v1/ai/runs?project_id=1&limit=10&offset=0`: historico IA paginado.
- `GET /api/v1/ai/runs?project_id=1&member_user_id=2&limit=10&offset=0`: historico IA por membro.
- `POST /api/v1/sandbox/python`: executa Python em container isolado.
- `GET /api/v1/sandbox/runs?project_id=1&limit=10&offset=0`: historico sandbox paginado.
- `GET /api/v1/sandbox/runs?project_id=1&member_user_id=2&limit=10&offset=0`: historico sandbox por membro.

Permissoes de projeto:

- `owner`: gerencia membros, executa IA/Sandbox e consulta historico.
- `editor`: executa IA/Sandbox e consulta historico.
- `viewer`: consulta historico apenas.

Veja payloads em `docs/API_EXAMPLES.md`.

## Avisos tecnicos

- Nunca execute codigo gerado por usuarios sem sandbox real. Esta base usa Docker como primeiro nivel de isolamento; para producao, avalie gVisor, Firecracker ou ambiente efemero gerenciado.
- IA nao garante codigo correto, seguro ou licenciado. Toda alteracao gerada deve passar por lint, testes, revisao humana e analise de seguranca.
- Configure limites de custo e tokens antes de expor endpoints publicamente.
