# Fase 2 — motor local de pesquisa

Escopo autorizado pelo pedido de implementação: contratos v1, evidências verificáveis, recuperação por embeddings, grafo LangGraph, cliente local de inferência, CLI de casos/lotes, comparação na calibração e revisão independente. API, fila durável, banco, migrações, interface e FinOps completo ficam fora desta entrega. Os ADRs permanecem Proposed.

O alvo é o problema principal histórico ASRS na taxonomia v0, sem equivalência com causa raiz, severidade ou tipo de incidente. O resultado do motor nunca registra uma decisão de revisor.

Cada entrada identifica relato, grupo, versão e SHA-256 dos bytes UTF-8 exatos da narrativa, sem normalização. Trechos usam offsets opcionais em pontos de código Unicode, base zero, intervalo [start, end), ou correspondência literal quando ambos os offsets estão ausentes. Texto vazio, versão incompatível e evidência ausente são inválidos. Correspondência textual não demonstra sustentação semântica.

Todo resultado identifica entrada, esquema, grafo, prompt, configuração do modelo, índice, tentativas, erros e encaminhamentos. Apenas uma proposta que passou por todas as checagens pode ser publicada como análise estruturalmente válida. Ambiguidade e insuficiência de evidência resultam em revisão; falhas de infraestrutura resultam em estado técnico distinto. Correções e tentativas técnicas têm limites explícitos, sem retries ocultos.

Critérios de aceite: contratos executáveis e sincronizados com JSON Schema; rejeição de evidências inexistentes e versões incorretas; grafo limitado com casos válidos, ambíguos e falhas; recuperação sem próprio relato/grupo e sem referências; execução real local distinguida de testes sintéticos; comparação que contabiliza todas as 418 consultas de calibração; teste final integralmente reservado. Não se exige superar o baseline e não existe limiar operacional aprovado.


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
