# Revisão científica independente — fase 1

**Veredicto: Sound with caveats.** A evidência sustenta a conclusão de que existe um baseline histórico reproduzível para comparar o motor da fase 2. Não sustenta aprovação operacional, estimativa de risco, causalidade nem generalização temporal. A conferência final validou os dez hashes de fontes e configuração e o hash do manifesto no artefato reexecutado.

Revisão em contexto independente, com a skill `scientific-review`. Portões de dados, validade estatística e ML em profundidade standard: modelo interno em desenvolvimento, sem publicação externa ou uso operacional. Avaliação de LLM e calibração probabilística não se aplicam nesta entrega.

## Verificações executadas

| Verificação | Resultado e evidência |
| --- | --- |
| Origem e integridade | Leitura da fonte por `load_reports` verificou hashes e contagens dos três arquivos originais: 47.723 relatos. Hash do JSONL limpo também conferido independentemente. Dados brutos foram somente lidos nesta revisão. |
| Contagens e unicidade | Recontados 37.426 relatos limpos, todos com ACNs únicos, e 2.089 relatos no recorte de manutenção. O recorte bruto tinha 2.498, com 409 excluídos na limpeza. |
| Taxonomia | Recalculados Human Factors 716, Procedure 497, Aircraft 421, Documentation 182, Company Policy 135, Parts and Tools 108 e Other Operations 30. O alvo mede `Primary Problem` histórico. |
| Grupos e partições | Recontadas 2.089 atribuições e 2.087 grupos finais: desenvolvimento 1.254, calibração 418, teste 417. Zero interseção entre todos os pares de partições, tanto para grupos finais como para grupos originais. |
| Duplicação aproximada | Recalculado o par ACN 1694601/1694779 com cinco palavras por shingle: interseção 221, união 249, Jaccard 0,8875502008032129. O par fica no mesmo grupo. O algoritmo inspecionado usa índice invertido, contagens de interseção e fechamento transitivo. |
| Entradas e treino | Inspeção de `baseline.py`: features limitadas a `narrative`; TF-IDF dentro do pipeline treinado em desenvolvimento e reajustado em cada fold. Dummy treinado no mesmo desenvolvimento. Configuração fixa, sem busca de hiperparâmetros. |
| Preservação do teste | As 418 predições salvas cobrem exatamente os ACNs da calibração, sem repetição; targets e grupos conferem com o manifesto. Nenhuma predição de teste. A execução inspecionada calcula apenas metadados do teste e não faz inferência nele. |
| Métricas independentes | Matriz de confusão reconstruída das predições, sem reutilizar a função de métricas do projeto: macro F1 0,3090702813343307 e accuracy 0,44976076555023925; Dummy macro F1 0,07282913165266106 e accuracy 0,34210526315789475. Matriz e valores do artefato conferem. |
| Incerteza pareada | Bootstrap por grupo refeito independentemente, com 1.000 reamostragens e semente 42: diferença de macro F1 0,23624114968166962, intervalo percentil 95% [0,19231339028108416; 0,28033684235143386]. |
| Variação no desenvolvimento | Recalculados média e desvio amostral a partir dos três scores salvos; conferem. Os três folds registram zero grupos compartilhados. A revisão verificou a implementação e os agregados; não treinou modelos adicionais para repetir os folds. |
| Rastreabilidade | Hash do manifesto de partições conferido contra o artefato. Há versões de Python/pacotes, configuração e hashes de fontes; revisão Git reconhece árvore com alterações locais. Após estabilização e reexecução, os dez hashes de fontes e configuração conferem com os arquivos atuais. |

## Ressalvas que acompanham o benchmark

1. **População selecionada.** Dos 409 relatos de manutenção excluídos, os motivos não exclusivos incluem anomalias ambíguas 170, fatores humanos ambíguos 92, problema principal ambíguo 110, função ambígua 42, problema principal ausente 7, rótulos divergentes em duplicatas 7, anomalias conflitantes 5 e narrativa ausente 1. O benchmark representa os casos determinados retidos, sem medir desempenho em casos ambíguos ou encaminhamento humano.
2. **Classes raras e heterogêneas.** Parts and Tools acerta 1 de 22 exemplos de calibração; Other Operations acerta 0 de 6 e não recebe predições. A macro F1 agregada não deve ocultar essas falhas. Other Operations reúne problemas distintos por conveniência do primeiro experimento, sem validação especializada desse agrupamento.
3. **Generalização limitada.** A separação aleatória por grupos estima concordância no corpus histórico selecionado. Não é avaliação prospectiva, temporal ou de relatos operacionais atuais. O intervalo bootstrap é condicional ao modelo treinado e a esta amostra, sem cobrir variabilidade do treino, anotação, viés da limpeza ou drift. O desvio dos folds é descritivo, pois os treinos são correlacionados.
4. **Teste reservado, sem estimativa final.** Os 417 casos permanecem disponíveis para uma comparação final futura. Taxonomia e recorte foram definidos com distribuições do corpus completo antes das partições; o teste não equivale a uma nova coleta independente dessas decisões. Não há limiar de release operacional aprovado.
5. **Fonte e similaridade.** O corpus é uma cópia de terceiros de relatos voluntários; fidelidade à exportação oficial, compatibilidade dos termos de uso e avaliação humana especializada continuam não verificadas. A pontuação alterada da cópia e o período encerrado em março de 2022 limitam interpretação. Jaccard >= 0,80 reduz duplicação textual, sem garantir detecção de paráfrases.
6. **Custo e probabilidades.** Tempos de uma execução local, em lote e com uma thread, não são SLA. Não há custo de infraestrutura monetizado. Não houve calibração probabilística; probabilidades da regressão com pesos balanceados não são estimativas validadas de risco.

## Conclusão suportada

As afirmações de contagem são descritivas e foram recomputadas. A comparação é preditiva, condicional à calibração histórica: o modelo simples supera a predição majoritária nesse protocolo, mas apresenta desempenho fraco em classes raras. Isso fornece uma referência mensurável para a fase 2, sem justificar implantação operacional. Não há afirmação causal nem alegação de superioridade externa.

Fontes revisadas: [protocolo](plan.md), [partições](../dataset/particoes.md), [benchmark](../dataset/benchmark.md), [limpeza](../dataset/limpeza.md), [manifesto](../../evaluation/datasets/asrs-maintenance-v1.json) e [artefato com predições](../../evaluation/experiments/asrs-maintenance-baseline-v1.json). Nenhuma narrativa foi copiada para esta revisão.
