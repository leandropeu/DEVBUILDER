# Escalabilidade, custos e riscos

## IA

- Aplique budget por usuario, projeto, workspace e dia.
- Registre tokens estimados, provedor, modelo, latencia e status.
- Use fallback por capacidade: modelo barato para classificacao, modelo forte para geracao/refatoracao.
- Use cache semantico apenas para prompts nao sensiveis.

## Sandbox

- Docker e suficiente para desenvolvimento e MVP controlado.
- Para multi-tenant publico, prefira gVisor, Firecracker ou jobs efemeros em infraestrutura isolada.
- Bloqueie rede por padrao e libere apenas por politica explicita.

## Limites da IA

- Pode gerar codigo inseguro, incorreto, incompatível com licencas ou com bugs sutis.
- Nao deve aplicar mudancas automaticamente em producao.
- Mitigacao: testes, revisao humana, SAST/DAST, SBOM, lockfiles e trilha de auditoria.

