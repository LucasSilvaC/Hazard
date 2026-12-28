# Responsabilidades da fase 2

| Responsável | Arquivos de escrita exclusivos | Entrega |
| --- | --- | --- |
| Contratos | `apps/ai-worker/hazard_worker/contracts.py`, `validation.py`, `tests/test_contracts.py`, `contracts/schemas/analysis-*.json`, `contracts/schemas/README.md` | Contratos e validadores, TDD |
| Recuperação | `apps/ai-worker/hazard_worker/retrieval.py`, `corpus.py`, `tests/test_retrieval.py` | Índice local por embeddings e projeção segura, TDD |
| Principal | Demais arquivos novos do worker, documentação e integração | Grafo, provider, CLI, benchmark, validação e revisão final |
| Revisor independente | `docs/phase-2/review.md` | Revisar fluxo, isolamento dos dados e força das afirmações; sem alterar implementação |

Nenhum agente deve alterar arquivos de dados, partições, taxonomia, baseline ou fontes da fase 1. Comunicação de interfaces precede a integração. Agentes podem ler os arquivos dos demais; escrita permanece exclusiva.

## Situação da continuação em 26/12/2026

- Concluídos nesta janela: lote legado 418/418 e relatório com desvio explícito; fronteira somente narrativa por TDD HTTP; prompt/grafo v2 e contrato interno separado; preservação de respostas brutas; suíte de 120 testes; regressão de 33 testes da fase 1; lote estrito 418/418 e comparação completa; exemplo sintético real separado; documentação e verificação de preservação.
- Revisão independente escreve exclusivamente `review.md`; implementação, testes e demais documentos ficaram com o executor principal nesta continuação.
- Bloqueador funcional permanece: cobertura de conclusões válidas **0/418**. A entrega técnica e os lotes completos não encerram a fase 2. Próximo experimento precisa ser explícito; orçamento de API e avaliação especializada continuam pendentes. Nenhum ajuste de dados, taxonomia ou baseline foi feito.


## Fechamento de pesquisa da fase 2 — funcional v3

Fase 2 encerrada para pesquisa, com revisão independente favorável com ressalvas.
418/418:18 publicações (4,31%),400 revisões,zero falhas técnicas.
Macro F1 0,017194 e accuracy 7/418, inferiores ao baseline (macro F1 0,309070).
Há demonstração funcional limitada; baixa cobertura, abstenções excessivas e
erros de seleção de fatores permanecem documentados. Sem aprovação operacional.

Preservados fase 1,baseline,ensaios anteriores e417 relatos do teste reservado.
Cinco ADRs Proposed; escolha do Qwen3 4B experimental,fixada no protocolo.
Validação final:229 testes na pasta worker e33 da fase1,Ruff,compileall,pip check
e links passaram. Registro detalhado em docs/phase-2/execution.md.

[Benchmark completo](benchmark-functional-v3.md) · [Protocolo](experiment-functional-v3.md) · [Exemplos predefinidos](examples-functional-v3.md) · [Revisão independente](review-functional-v3-final.md).
