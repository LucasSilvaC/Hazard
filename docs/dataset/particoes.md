# Manutenção v1 e taxonomia v0

A fase 1 usa **2.089 relatos de manutenção** do [ASRS limpo v1](limpeza.md), distribuídos em **2.087 grupos independentes entre partições**. O [manifesto versionado](../../evaluation/datasets/asrs-maintenance-v1.json) registra cada ACN, rótulo original, alvo agregado, grupo original, grupo final e partição. Os textos permanecem no corpus limpo local.

O alvo deste primeiro experimento é `Primary Problem`, o problema principal atribuído pelo ASRS. Ele mede concordância com a classificação histórica e não estabelece tipo de incidente, causalidade ou segurança operacional. A seleção mantém a regra já documentada: função do relator contendo `Technician` ou anomalia contendo `Maintenance`. Não se ampliou o domínio para atingir a meta preliminar de aproximadamente 5.000 relatos.

## Taxonomia v0

O [mapeamento completo](../../evaluation/datasets/taxonomy-v0.json) preserva os rótulos originais. A agregação foi fixada antes do treino e usa a distribuição dos rótulos para viabilizar a cobertura das classes.

| Classe | Rótulos originais | Total | Desenvolvimento | Calibração | Teste reservado |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Human Factors | Human Factors | 716 | 430 | 143 | 143 |
| Aircraft | Aircraft | 421 | 253 | 84 | 84 |
| Procedure | Procedure | 497 | 299 | 99 | 99 |
| Company Policy | Company Policy | 135 | 81 | 27 | 27 |
| Documentation | Manuals, MEL, Chart Or Publication, Logbook Entry | 182 | 109 | 37 | 36 |
| Parts and Tools | Equipment / Tooling, Incorrect / Not Installed / Unavailable Part | 108 | 64 | 22 | 22 |
| Other Operations | Demais problemas principais determinados | 30 | 18 | 6 | 6 |
| **Total** | | **2.089** | **1.254** | **418** | **417** |

`Other Operations` é uma classe heterogênea com apenas seis exemplos em cada holdout. Sua métrica tem alta variabilidade e não comprova capacidade para cada rótulo raro individual. As classes agregadas também não recebem validação de especialistas nesta etapa.

## Agrupamento e divisão

1. Preservar os grupos construídos na limpeza em toda a fonte, inclusive conexões transitivas por relatos excluídos.
2. No recorte de manutenção, comparar conjuntos de sequências de cinco palavras consecutivas, ignorando caixa e pontuação. Narrativas com menos de cinco palavras usam a sequência completa de termos.
3. Unir todos os pares com Jaccard pelo menos 0,80, aplicando fechamento transitivo junto aos grupos existentes. O identificador final é o menor identificador de grupo na ordenação textual.
4. Ordenar ACNs e grupos de forma estável; embaralhar empates com semente 42; atribuir grupos inteiros minimizando o desvio das contagens por classe e volume em relação a 60%/20%/20%. A estratificação é aproximada porque um grupo nunca é dividido.

A auditoria identificou **um par aproximado**, ACNs `1694601` e `1694779`: 221 shingles compartilhados em 249 na união, Jaccard **0,8875502**. Os dois pertencem ao mesmo grupo final. Um segundo agrupamento de dois relatos já vinha da limpeza. O desenvolvimento tem 1.252 grupos; calibração e teste têm respectivamente 418 e 417. Nenhum grupo original ou final cruza partições.

O detector cobre sobreposição literal com mudanças pequenas. Ele não assegura ausência de paráfrases, relatos relacionados sem referência explícita ou semelhanças semânticas. A divisão não é temporal: seus resultados não estimam generalização para incidentes futuros.

## Entradas e uso das partições

Somente `narrative` entra no TF-IDF e no classificador. Sinopse, problema principal, fatores, anomalias e funções do relator servem exclusivamente para seleção, referência ou auditoria. A regra de seleção torna inadequado tratar a presença de anomalia de manutenção como alvo neste recorte.

- Desenvolvimento: ajuste do vocabulário e do modelo; validação cruzada interna sempre por grupo final.
- Calibração: avaliação separada do modelo fixado. O nome da partição não implica que as probabilidades estejam calibradas.
- Teste: reservado para comparação futura com o motor de IA; não calcular métricas nem selecionar configuração nele nesta fase.

O leitor verifica o corpus inteiro e suas atribuições por integridade. Essa leitura mecânica não usa o teste para ajustar ou pontuar o baseline.

## Reprodução e validação

Com os arquivos de origem e limpos já reproduzidos, execute em `evaluation/`:

```powershell
python -m hazard_eval.partition datasets/asrs-hf-2012-2022-clean-v1.json datasets/taxonomy-v0.json datasets/asrs-maintenance-v1.json
python -m pytest tests/test_partition.py -q
```

O manifesto contém hashes da fonte limpa, do manifesto de limpeza e da taxonomia; não depende de caminhos absolutos ou horários. Duas gerações reais produziram bytes idênticos, SHA-256 `fe1afb267c588e0f5b1bfde68cc8038878f950ccf16adff1961a542aad994ff0`.

O leitor rejeita adulterações no corpus, cobertura incompleta ou repetida de ACNs, alvos incompatíveis, grupos separados, auditoria de duplicatas alterada, configurações divergentes e resumos incorretos. Ele recompõe grupos e partições antes de entregar os relatos. Os testes usam relatos sintéticos; a execução real também conferiu os 2.089 relatos.

## Limitações e exclusões

O bruto tinha 2.498 relatos no recorte proposto. A população disponível após a limpeza é mais restrita e não representa os casos excluídos. `Ambiguous`, outros rótulos incertos e inconsistências continuam na auditoria de exclusões da fonte, fora do treino. O baseline não avalia encaminhamento para revisão humana; essa capacidade precisará de uma amostra própria, incluindo casos ambíguos.

As classificações históricas são referências sujeitas a erro. O conjunto é voluntário, encerra-se em março de 2022 e usa uma cópia cuja fidelidade à base oficial e compatibilidade de termos ainda não foram verificadas. A agregação de classes e o recorte terão de ser revistos com especialistas antes de qualquer uso operacional.
