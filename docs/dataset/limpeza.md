# ASRS limpo v1

A versão limpa manteve **37.426 de 47.723 relatos (78,4%)** e excluiu **10.297 (21,6%)**. Cada registro é rastreável pelo ACN, pela partição e pela linha de origem. A fonte cobre janeiro de 2012 a março de 2022.

- [Dataset limpo em JSONL](../../evaluation/datasets/clean/asrs-hf-2012-2022-clean-v1.jsonl)
- [Auditoria de exclusões em JSONL](../../evaluation/datasets/clean/asrs-hf-2012-2022-clean-v1-exclusions.jsonl)
- [Manifesto da limpeza](../../evaluation/datasets/asrs-hf-2012-2022-clean-v1.json)
- [Manifesto da fonte](../../evaluation/datasets/asrs-hf-2012-2022.json)

Os arquivos JSONL são gerados localmente e ficam fora do Git. O manifesto registra a revisão e os hashes da fonte, a edição e o hash da taxonomia, os hashes das saídas, os motivos de exclusão e a distribuição de rótulos.

## Resultado por partição de origem

| Partição | Originais | Mantidos | Excluídos |
| --- | ---: | ---: | ---: |
| `train` | 38.655 | 30.281 | 8.374 |
| `validation` | 4.295 | 3.379 | 916 |
| `test` | 4.773 | 3.766 | 1.007 |
| **Total** | **47.723** | **37.426** | **10.297** |

## Critérios aplicados

1. **Elegibilidade.** O relato precisa de narrativa principal utilizável, ACNs e mês válidos e um `Primary Problem` reconhecido e determinado. A ausência de fatores contribuintes, anomalias, função ou fatores humanos é registrada em `missing_auxiliary_labels`. Entre os relatos mantidos, 8.512 têm fatores humanos ausentes, 285 têm função ausente e 7 têm anomalias ausentes. Rótulos auxiliares presentes continuam sujeitos às verificações de validade, incerteza e consistência. Um relato pode ter vários motivos de exclusão.
2. **Texto e rastreabilidade.** `narrative_original` e `second_narrative_original` preservam os textos da exportação, incluindo espaços e quebras de linha. `narrative` e `second_narrative` são as versões normalizadas. O baseline usa `narrative`. Trechos de evidência devem ser verificados na versão textual que o motor tiver recebido. `source_split` e `source_line` localizam a origem de cada relato.
3. **Duplicatas e relatos relacionados.** Duplicatas exatas são comparadas após normalizar espaços e caixa. Rótulos válidos divergentes geram exclusão auditada. Quando os rótulos concordam, o gerador prioriza uma segunda narrativa disponível e desempata pelo menor ACN. O `group_id` reúne vínculos por ACN e variantes com a mesma sequência de termos, incluindo diferenças de caixa, espaços e parte da pontuação. Os vínculos são construídos antes das exclusões para preservar conexões transitivas. O resultado contém 37.409 grupos com relatos mantidos, dos quais 17 têm mais de um relato.

## Particionamento

As partições da fonte são metadados. Ao gerar desenvolvimento, calibração e teste, atribua cada `group_id` a uma única partição e verifique que nenhum grupo cruza as fronteiras. O agrupamento textual cobre variantes com os mesmos termos na mesma ordem. Casos com palavras adicionadas, removidas ou reordenadas ainda exigem revisão. [Protocolo de avaliação do Hazard](../adr/adr-0004-corpus-asrs-e-avaliacao.md).

## Reprodução

Em `evaluation/`, com Python 3.12 ou superior e os arquivos brutos baixados, execute:

```powershell
python -m hazard_eval.clean datasets/asrs-hf-2012-2022.json ../docs/asrs/ASRS_CodingTaxonomy.pdf
python -m pytest -q
```
