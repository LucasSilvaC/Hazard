# Concordância IA–IA — validação didática

Referência: scientific-ai-specialist.v1. Julgamentos humanos: zero. Esta comparação não estabelece calibração humana ou precisão absoluta.

| Partição | Dimensão | Pares / avaliáveis | Cobertura | Exata | Kappa | Critério IA |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| adjustment | fidelity | 4/6 | 0.6667 | 0.7500 | 0.0000 | não demonstrado |
| adjustment | support | 4/6 | 0.6667 | 0.5000 | 0.0000 | não demonstrado |
| adjustment | relevance | 4/18 | 0.2222 | 0.5000 | 0.2000 | não demonstrado |
| adjustment | uncertainty | 4/18 | 0.2222 | 0.7500 | 0.0000 | não demonstrado |
| confirmation | fidelity | 5/12 | 0.4167 | 0.4000 | 0.0000 | não demonstrado |
| confirmation | support | 5/12 | 0.4167 | 0.4000 | 0.2105 | não demonstrado |
| confirmation | relevance | 5/36 | 0.1389 | 0.2000 | -0.2500 | não demonstrado |
| confirmation | uncertainty | 5/36 | 0.1389 | 0.8000 | 0.0000 | não demonstrado |

Critérios na confirmação: não demonstrados.
Erros do juiz preservados: {"invalid_judge_output": 13, "context_limit": 1}. Divergências: 97.
Matrizes por dimensão e hashes estão nos JSONs locais. Ajuste é diagnóstico; confirmação não foi usada para retreinar o juiz.

As 97 divergências incluem notas numéricas diferentes e divergências entre nota
numérica e não avaliável. Matrizes e kappas usam somente pares numéricos. As
14 tentativas com falha permanecem separadas e reduzem a cobertura.

A recomputação aritmética separada conferiu as oito matrizes, concordâncias
e kappas. Duas reproduções dos artefatos geraram manifestos idênticos.

Parecer e referências científicas: [revisão do subagente](ai-specialist-review-v1.md).

Escopo de leitura do revisor IA: Every current narrative and published analysis read in full. Neighbor narratives up to1800 chars read in full; longer neighbors read as deterministic sentence extracts (beginning,end and lexical-overlap passages) with per-neighbor lengths recorded. Relevance ratings are preliminary analogy screening, not exhaustive technical validation. No historical labels or Ollama ratings used.
