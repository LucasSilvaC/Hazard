# Fase 1 — protocolo e execução

Objetivo autorizado: concluir dados e baseline de pesquisa, sem alterar API, persistência ou aplicações.

## Protocolo fixado antes do treino

- População: manutenção segundo a regra existente, no ASRS limpo v1 (2.089 relatos). A meta de aproximadamente 5.000 é ajustada à cobertura observada; não ampliar o domínio para atingir uma contagem.
- Alvo: `Primary Problem`, problema principal atribuído pelo ASRS, sem equiparar a tipo de incidente ou causa raiz.
- Taxonomia v0: Human Factors, Aircraft, Procedure, Company Policy; Documentation reúne Manuals, MEL, Chart Or Publication, Logbook Entry; Parts and Tools reúne Equipment / Tooling e Incorrect / Not Installed / Unavailable Part; Other Operations reúne as demais classes determinadas. Preservar rótulo original. Esta última classe é heterogênea e exige leitura separada das métricas.
- Entrada: somente `narrative`. Sinopse e todos os rótulos históricos ficam fora das features.
- Duplicatas: preservar `group_id` da limpeza e unir pares de manutenção com Jaccard de shingles de cinco palavras >= 0,80; auditar pares e aplicar fechamento transitivo antes de dividir. Esse critério é conservador e não prova ausência de paráfrases.
- Partições por grupo: desenvolvimento 60%, calibração 20%, teste final 20%; semente 42, estratificação aproximada. Ordenação estável, manifesto com ACNs, grupos, contagens, configuração e hashes. Partições originais não são usadas.
- Primária: macro F1 com ordem fixa das sete classes; secundárias: precisão, revocação, F1 e suporte por classe, matriz de confusão, accuracy. Comparador: predição da classe majoritária treinada em desenvolvimento.
- Modelo fixo: TF-IDF unigramas/bigramas, min_df=2, max_df=1.0 e sublinear_tf=True; regressão logística C=1, class_weight=balanced, max_iter=1000, random_state=42. Sem seleção no teste. Ajustes aprendidos apenas em desenvolvimento. Calibração nesta fase é avaliação de desenvolvimento, sem alegar probabilidades calibradas.
- Sucesso da entrega: reconstrução determinística, zero grupos compartilhados, ausência de campos de referência nas features, baseline executado e relatório honesto mesmo se não superar o comparador. Não há limiar de uso operacional aprovado.
- Teste final reservado para comparações futuras do motor. Nesta fase publicar métricas de calibração e variação por validação cruzada agrupada e estratificada de três folds dentro do desenvolvimento (seed=42); não consumir teste final. Intervalo descritivo da diferença de macro F1 por bootstrap pareado de grupos na calibração, 1.000 repetições e seed=42; não implica significância ou aprovação operacional. Relatar composição e erros de calibração por ano. A divisão aleatória mede interpolação histórica, sem simular implantação no futuro.
- Ambiguous e outras exclusões permanecem auditados na fonte, fora do treino; futura avaliação de revisão humana precisa de amostra própria.

## Responsabilidades

1. Agente dados: `evaluation/hazard_eval/partition.py`, `evaluation/tests/test_partition.py`, taxonomia e manifesto das partições, documentação do protocolo de dados.
2. Agente baseline: `evaluation/hazard_eval/baseline.py`, `evaluation/tests/test_baseline.py`, dependências/lock e artefatos de benchmark. Interface de entrada acordada com dados.
3. Agente revisão: revisão científica independente; somente `docs/phase-1/review.md`.
4. Principal: integração, documentação existente e roadmap, execução final e correção dos bloqueadores.

## Validação

Baseline anterior: 18 testes passaram; hash e contagem do limpo conferidos. Exigir testes de vazamento por grupo, reprodução e rejeição de adulteração, treino só com narrativa e tratamento de erros. Executar pipeline real, repetir partições e conferir hashes, executar suite completa e revisão independente antes de encerrar.
