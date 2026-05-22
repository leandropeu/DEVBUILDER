# Sandbox DEVBUILDER

A sandbox inicial executa codigo Python em containers Docker efemeros com:

- rede desabilitada;
- filesystem do script montado como somente leitura;
- limite de memoria;
- limite de CPU;
- limite de processos;
- timeout por execucao;
- capabilities removidas.

Este isolamento e adequado para desenvolvimento e MVP privado. Para produto publico multi-tenant, use isolamento mais forte como gVisor, Firecracker ou ambientes descartaveis em infraestrutura separada.

