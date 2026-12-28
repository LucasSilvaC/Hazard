# Comparação local da fase 3

O [subagente científico](ai-specialist-review-v1.md) revisou 54 análises com
216 notas e parecer favorável com ressalvas para aprendizado. A
[concordância IA–IA](ai-agreement-v1.md) não demonstrou os critérios do piloto;
o juiz local não foi usado para selecionar versões.

Resultados descritivos na mesma coorte histórica de 418 relatos e sete classes. O teste final permanece reservado. A fase 3 continua aberta.

| Braço | Recebidos | Macro F1 | Accuracy | Cobertura | Estados |
| --- | ---: | ---: | ---: | ---: | --- |
| tfidf_logistic_regression | 418/418 | 0.309070 | 0.449761 | 100.0000% | predicted=418, missing=0 |
| fixed_v3 | 418/418 | 0.017194 | 0.016746 | 4.3062% | completed=18, review_required=400, technical_failure=0, missing=0 |
| single_call | 418/418 | 0.016712 | 0.014354 | 5.7416% | completed=24, review_required=394, technical_failure=0, missing=0 |
| budget_local | 340/418 | 0.015307 | 0.014354 | 4.5455% | completed=19, review_required=321, technical_failure=0, missing=78 |

No baseline, cobertura mede predições de classe; nos modelos, publicações mecanicamente válidas. Nenhuma das duas medidas representa aceite humano.

| Braço | Tokens entrada/saída conhecidos | p50 / p95 nós (s) | Soma nós (s) | Subtotal API USD | Total API estimado USD | Uso desconhecido | Cache | Bloqueios |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| tfidf_logistic_regression | indisponível | indisponível | indisponível | indisponível | indisponível | indisponível | indisponível | indisponível |
| fixed_v3 | 1114257/165781 | 14.804 / 44.926 | 14596.165 | 0 | 0 | 0 | 0 | 0 |
| single_call | 476229/146432 | 46.884 / 78.882 | 21187.020 | 0 | 0 | 0 | 0 | 0 |
| budget_local | 919822/134893 | 31.909 / 71.103 | 21532.797 | 0 | 0 | 0 | 0 | 0 |

Preço de tokens da API Ollama local: USD 0; isto não mede custo econômico total. Custo por análise aceita indisponível em todos os braços: sem julgamentos humanos carregados, há zero aceites observados. Embeddings, juiz, hardware, energia e depreciação não monetizados.

## tfidf_logistic_regression

Métricas no denominador integral; ausências, revisões e falhas contam como erro.

| Classe | Precisão | Revocação | F1 | Suporte |
| --- | ---: | ---: | ---: | ---: |
| Human Factors | 0.538462 | 0.538462 | 0.538462 | 143 |
| Aircraft | 0.496000 | 0.738095 | 0.593301 | 84 |
| Procedure | 0.341772 | 0.272727 | 0.303371 | 99 |
| Company Policy | 0.303030 | 0.370370 | 0.333333 | 27 |
| Documentation | 0.366667 | 0.297297 | 0.328358 | 37 |
| Parts and Tools | 0.125000 | 0.045455 | 0.066667 | 22 |
| Other Operations | 0.000000 | 0.000000 | 0.000000 | 6 |

Matriz: referências nas linhas, predições nas colunas.

| Referência | Human Factors | Aircraft | Procedure | Company Policy | Documentation | Parts and Tools | Other Operations | __abstain__ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Human Factors | 77 | 22 | 23 | 11 | 7 | 3 | 0 | 0 |
| Aircraft | 8 | 62 | 13 | 0 | 1 | 0 | 0 | 0 |
| Procedure | 24 | 29 | 27 | 11 | 6 | 2 | 0 | 0 |
| Company Policy | 8 | 2 | 5 | 10 | 2 | 0 | 0 | 0 |
| Documentation | 11 | 7 | 6 | 0 | 11 | 2 | 0 | 0 |
| Parts and Tools | 11 | 3 | 3 | 1 | 3 | 1 | 0 | 0 |
| Other Operations | 4 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |

## fixed_v3

Métricas no denominador integral; ausências, revisões e falhas contam como erro.

| Classe | Precisão | Revocação | F1 | Suporte |
| --- | ---: | ---: | ---: | ---: |
| Human Factors | 0.666667 | 0.027972 | 0.053691 | 143 |
| Aircraft | 0.500000 | 0.035714 | 0.066667 | 84 |
| Procedure | 0.000000 | 0.000000 | 0.000000 | 99 |
| Company Policy | 0.000000 | 0.000000 | 0.000000 | 27 |
| Documentation | 0.000000 | 0.000000 | 0.000000 | 37 |
| Parts and Tools | 0.000000 | 0.000000 | 0.000000 | 22 |
| Other Operations | 0.000000 | 0.000000 | 0.000000 | 6 |

Matriz: referências nas linhas, predições nas colunas.

| Referência | Human Factors | Aircraft | Procedure | Company Policy | Documentation | Parts and Tools | Other Operations | __abstain__ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Human Factors | 4 | 1 | 1 | 0 | 2 | 1 | 0 | 134 |
| Aircraft | 0 | 3 | 0 | 0 | 0 | 1 | 0 | 80 |
| Procedure | 2 | 1 | 0 | 0 | 1 | 0 | 0 | 95 |
| Company Policy | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 27 |
| Documentation | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 36 |
| Parts and Tools | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 22 |
| Other Operations | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6 |

Operações registradas: `{"correct": 104, "finalize": 418, "infer": 522, "retrieve": 418, "validate": 522}`. Erros, inclusive recuperados: 0. Tentativas de inferência com uso desconhecido: 0.

## single_call

Métricas no denominador integral; ausências, revisões e falhas contam como erro.

| Classe | Precisão | Revocação | F1 | Suporte |
| --- | ---: | ---: | ---: | ---: |
| Human Factors | 1.000000 | 0.006993 | 0.013889 | 143 |
| Aircraft | 0.384615 | 0.059524 | 0.103093 | 84 |
| Procedure | 0.000000 | 0.000000 | 0.000000 | 99 |
| Company Policy | 0.000000 | 0.000000 | 0.000000 | 27 |
| Documentation | 0.000000 | 0.000000 | 0.000000 | 37 |
| Parts and Tools | 0.000000 | 0.000000 | 0.000000 | 22 |
| Other Operations | 0.000000 | 0.000000 | 0.000000 | 6 |

Matriz: referências nas linhas, predições nas colunas.

| Referência | Human Factors | Aircraft | Procedure | Company Policy | Documentation | Parts and Tools | Other Operations | __abstain__ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Human Factors | 1 | 4 | 1 | 0 | 1 | 2 | 0 | 134 |
| Aircraft | 0 | 5 | 0 | 0 | 0 | 2 | 0 | 77 |
| Procedure | 0 | 3 | 0 | 0 | 2 | 1 | 0 | 93 |
| Company Policy | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 27 |
| Documentation | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 36 |
| Parts and Tools | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 21 |
| Other Operations | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6 |

Operações registradas: `{"finalize": 418, "infer": 418, "validate": 418}`. Erros, inclusive recuperados: 0. Tentativas de inferência com uso desconhecido: 0.

## budget_local

Métricas no denominador integral; ausências, revisões e falhas contam como erro.

| Classe | Precisão | Revocação | F1 | Suporte |
| --- | ---: | ---: | ---: | ---: |
| Human Factors | 0.375000 | 0.020979 | 0.039735 | 143 |
| Aircraft | 0.600000 | 0.035714 | 0.067416 | 84 |
| Procedure | 0.000000 | 0.000000 | 0.000000 | 99 |
| Company Policy | 0.000000 | 0.000000 | 0.000000 | 27 |
| Documentation | 0.000000 | 0.000000 | 0.000000 | 37 |
| Parts and Tools | 0.000000 | 0.000000 | 0.000000 | 22 |
| Other Operations | 0.000000 | 0.000000 | 0.000000 | 6 |

Matriz: referências nas linhas, predições nas colunas.

| Referência | Human Factors | Aircraft | Procedure | Company Policy | Documentation | Parts and Tools | Other Operations | __abstain__ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Human Factors | 3 | 1 | 0 | 0 | 3 | 1 | 0 | 135 |
| Aircraft | 0 | 3 | 0 | 0 | 0 | 1 | 0 | 80 |
| Procedure | 3 | 0 | 0 | 0 | 1 | 0 | 0 | 95 |
| Company Policy | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 26 |
| Documentation | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 35 |
| Parts and Tools | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 22 |
| Other Operations | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6 |

Operações registradas: `{"correct": 91, "finalize": 340, "infer": 431, "retrieve": 340, "validate": 431}`. Erros, inclusive recuperados: 0. Tentativas de inferência com uso desconhecido: 0.

## Limitações

- Descriptive historical calibration only, already observed; final test remains reserved.
- One execution and seed; no estimate of between-run variation, superiority or causal savings.
- Historical node-boundary latency is not contemporaneous or end-to-end latency.
- New arms and judge share the local server concurrently; observed latency includes contention.
- Missing results remain errors over all 418 cases; zero scores without submissions are not observed model quality.
- Costs, tokens and latency of partial arms cover received records only, not the complete planned 418 cases.
- Local API token prices are zero; hardware, energy, depreciation and embedding use remain unmeasured.
- No human ratings loaded: zero observed acceptances is not evidence of zero acceptable analyses.
- Factor/relevance annotations and confirmed independent judge calibration remain unavailable.

Juiz não calibrado; nenhuma versão escolhida por suas notas. Todos os ADRs permanecem Proposed.

Coorte SHA-256: `72ec2e32f46b0819ef5fc3cf31e906c808c231f7c0b7ef85df081e7572ca7273`.
Protocolo SHA-256: `6941ef887e7503da8a966685d950702956a11239a5f90b8f4d888ce1db309e99`.
Hashes de entradas e fontes e detalhes das medições: `comparison.json`.
