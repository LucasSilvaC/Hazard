# Baseline de classificação — manutenção ASRS v1

Relatório gerado por `hazard_eval.baseline`. Mede concordância com `Primary Problem` do ASRS a partir da narrativa; não mede causa raiz nem segurança operacional.

Desenvolvimento: **1254** relatos; calibração: **418**; teste final reservado: **417**. Nenhuma predição ou métrica foi calculada no teste final.

## Resultados

| Modelo | Macro F1 em calibração | Accuracy em calibração | Macro F1 CV desenvolvimento (média ± desvio amostral) |
| --- | ---: | ---: | ---: |
| Classe majoritária | 0.0728 | 0.3421 | 0.0730 ± 0.0002 |
| TF-IDF + regressão logística | 0.3091 | 0.4498 | 0.3415 ± 0.0219 |

Diferença de macro F1 em calibração: **0.2362**; intervalo percentil bootstrap pareado por grupo de 95%: **[0.1923, 0.2803]**, 1000 reamostragens, semente 42, 418 grupos. O intervalo é condicional a este corpus e a este modelo; não cobre incerteza de anotação, viés de limpeza ou mudança temporal.

Validação cruzada agrupada e aproximadamente estratificada de três folds apenas no desenvolvimento, com TF-IDF reajustado em cada treino. Os folds são correlacionados; o desvio é descritivo, não um intervalo de confiança.

## Classes na calibração

| Classe | Precisão | Revocação | F1 | Suporte |
| --- | ---: | ---: | ---: | ---: |
| Human Factors | 0.5385 | 0.5385 | 0.5385 | 143 |
| Aircraft | 0.4960 | 0.7381 | 0.5933 | 84 |
| Procedure | 0.3418 | 0.2727 | 0.3034 | 99 |
| Company Policy | 0.3030 | 0.3704 | 0.3333 | 27 |
| Documentation | 0.3667 | 0.2973 | 0.3284 | 37 |
| Parts and Tools | 0.1250 | 0.0455 | 0.0667 | 22 |
| Other Operations | 0.0000 | 0.0000 | 0.0000 | 6 |

## Matriz de confusão

Linhas: rótulo de referência; colunas: predição, na ordem abaixo.

| Referência / predição | Human Factors | Aircraft | Procedure | Company Policy | Documentation | Parts and Tools | Other Operations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Human Factors | 77 | 22 | 23 | 11 | 7 | 3 | 0 |
| Aircraft | 8 | 62 | 13 | 0 | 1 | 0 | 0 |
| Procedure | 24 | 29 | 27 | 11 | 6 | 2 | 0 |
| Company Policy | 8 | 2 | 5 | 10 | 2 | 0 | 0 |
| Documentation | 11 | 7 | 6 | 0 | 11 | 2 | 0 |
| Parts and Tools | 11 | 3 | 3 | 1 | 3 | 1 | 0 |
| Other Operations | 4 | 0 | 2 | 0 | 0 | 0 | 0 |

Os três maiores fluxos de erro são: Procedure → Aircraft (29 relatos); Procedure → Human Factors (24 relatos); Human Factors → Procedure (23 relatos). Esses fluxos descrevem discordâncias com os rótulos históricos; não identificam qual interpretação está correta sem revisão humana.

Parts and Tools: 1 acertos em 22 referências de calibração. O suporte pequeno limita a interpretação; manter essa falha visível ao comparar o próximo motor.

Other Operations: 0 acertos em 6 referências de calibração. O suporte pequeno limita a interpretação; manter essa falha visível ao comparar o próximo motor.

## Recorte temporal da calibração

| Ano | Relatos | Accuracy logística | Accuracy majoritária |
| --- | ---: | ---: | ---: |
| 2012 | 65 | 0.5231 | 0.5077 |
| 2013 | 45 | 0.5333 | 0.4222 |
| 2014 | 33 | 0.6061 | 0.6061 |
| 2015 | 34 | 0.3824 | 0.4412 |
| 2016 | 15 | 0.2667 | 0.3333 |
| 2017 | 29 | 0.3793 | 0.4828 |
| 2018 | 14 | 0.4286 | 0.3571 |
| 2019 | 70 | 0.4000 | 0.2000 |
| 2020 | 47 | 0.4043 | 0.1489 |
| 2021 | 61 | 0.3934 | 0.1803 |
| 2022 | 5 | 1.0000 | 0.0000 |

## Protocolo, limites e decisão

O [protocolo fixado antes do treino](../phase-1/plan.md) usa somente `narrative`, sete classes e configuração fixa, sem busca de hiperparâmetros. A partição chamada calibração é usada aqui como validação; não houve calibração probabilística e os pesos balanceados não justificam interpretar probabilidades como risco.

O baseline fornece uma referência reproduzível para a fase 2. Não existe limiar de release operacional aprovado. O resultado histórico com separação por grupos não demonstra generalização para relatos futuros. Other Operations agrega classes distintas e tem pouco suporte; a limpeza exclui casos ambíguos e impõe uma população mais fácil que a fila operacional. Métricas de casos ambíguos e encaminhamento humano exigem amostra própria. Agrupamento por Jaccard limita duplicação textual sem provar ausência de paráfrases. Taxonomia e recorte foram definidos com distribuições do corpus completo antes das partições; o teste reservado não é uma validação externa independente dessas decisões.

Treino local: 1.299 s; predição dos 418 relatos de calibração: 0.110 s (0.2629 ms/relato, média de lote, sem I/O). Vocabulário: 40207 features. Uma execução com limite de uma thread; os tempos não são percentis nem SLA. Não houve chamadas pagas a modelos; custo da infraestrutura local não foi monetizado.

## Reprodução

Ambiente usado: Python 3.14.4; scikit-learn 1.9.1; Windows-11-10.0.26200-SP0; 16 CPUs lógicas disponíveis, limite de uma thread no cálculo.

Na pasta `evaluation/`, com o corpus limpo reproduzido e as partições geradas:

```powershell
python -m pip install -r requirements.txt
python -m hazard_eval.baseline datasets/asrs-maintenance-v1.json experiments/asrs-maintenance-baseline-v1.json ../docs/dataset/benchmark.md
python -m pytest -q
```

O [artefato JSON](../../evaluation/experiments/asrs-maintenance-baseline-v1.json) contém métricas sem arredondamento, predições da calibração por ACN, folds, intervalo bootstrap, versões e hashes de código/dados/configuração. Não contém narrativas. Predições e métricas são determinísticas no ambiente fixado; tempos variam por execução. O arquivo de dependências fixa o ambiente Python observado, mas não é um lock multiplataforma com hashes de wheels.

Revisão Git registrada: `f52b613df2a7c99116afed0cb2f755c1f0ef61d0`; árvore com alterações locais: `True`. Os hashes de fontes no JSON identificam o código efetivamente executado, incluindo arquivos ainda não commitados.
