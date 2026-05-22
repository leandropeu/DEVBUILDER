# Arquitetura

## Decisao inicial

O MVP usa monolito modular:

- `ai`: orquestracao de provedores LLM, fallback, budgets e telemetria.
- `sandbox`: execucao isolada de codigo gerado.
- `debugger`: analise estatica/dinamica, sugestoes e validacao.
- `workflow`: automacoes do tipo trigger -> condicao -> acao.
- `projects`: geracao e versionamento de aplicativos.

Essa escolha evita overhead de microservicos no inicio e preserva limites internos claros.

## Camadas

```text
UI -> API routers -> Services -> Repositories/Providers -> DB/AI/External
```

## Fluxo de depuracao automatica

1. Recebe codigo, stack trace, arquivos afetados e objetivo.
2. Executa analise estatica com AST, lint e regras de seguranca.
3. Executa testes em sandbox com timeout e limites.
4. Monta contexto minimo para LLM com erros, trechos relevantes e constraints.
5. Gera patch proposto.
6. Reexecuta analise estatica e testes.
7. Se passar, retorna diff e justificativa; se falhar, retorna diagnostico e proxima tentativa controlada.

## Motor de automacao

Modelo recomendado:

- Trigger: webhook, cron, evento interno, fila.
- Condition: expressao validada e limitada.
- Action: chamada HTTP, job interno, chamada LLM, envio de evento.

Todo workflow deve ser versionado, auditavel, idempotente quando possivel e executado em worker separado.

