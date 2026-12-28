# Avaliação técnica por IA para aprendizado — v1

O usuário autorizou um subagente com fundamentação científica para atuar como
avaliador técnico neste projeto de aprendizado, aceitando que sua avaliação
tenha erros. Esta decisão acrescenta uma revisão didática por IA à fase 3.

O agente designado é `scientific_specialist`, identificado nos artefatos como
`scientific-ai-specialist.v1`. Sua tarefa é estudar fontes científicas e oficiais,
revisar o processo e avaliar os 54 formulários pela rubrica hazard-review.v1.
As notas devem ser fixadas sem consultar previamente as notas do juiz Ollama.
As referências externas serão pesquisadas com consultas genéricas; os relatos
locais permanecem fora dessas consultas.

## Critério e identidade da evidência

A revisão será identificada como avaliação de IA. Os formulários e arquivos de
revisão humana permanecem preservados. Uma concordância entre o subagente e
o juiz local será denominada **concordância IA–IA**, com matrizes, cobertura,
concordância exata e kappa por dimensão. Não constitui referência humana ou
evidência de precisão absoluta: ambos os avaliadores podem concordar num erro.

Os critérios já aprovados do piloto permanecem: por dimensão em confirmação,
dez pares numéricos, cobertura avaliável >=80%, concordância exata >=80% e
kappa >=0,60. Falhas, ausências e notas não avaliáveis serão incluídas nos
denominadores pertinentes. Não se exige 100% de concordância; valores mínimos
não serão reduzidos após observar os resultados. Um resultado desfavorável
também é uma entrega válida para aprendizado e será publicado.

O protocolo do revisor registra fontes verificadas, identidade IA, amostra,
hashes e limitações antes de fixar notas. Ajuste e confirmação continuam
separados por grupo. A comparação usará notas congeladas, sem ajustar o juiz
a partir da confirmação.

## Entrega esperada

- Revisão científica do processo e julgamentos dos 54 formulários com justificativas.
- Arquivos exclusivos da IA, manifesto e hashes no diretório local
  `apps/ai-worker/.runtime/phase3-local-v1/ai-specialist-v1/`.
- Relatório público `ai-specialist-review-v1.md`, sem narrativas ou IDs dos relatos,
  com fontes e limitações explícitas.
- Comparação com o juiz em artefato separado, conservando o estado da
  calibração humana original como não estabelecido.

Esta revisão atende ao pedido de validação técnica didática. O checklist
original de pesquisa, os artefatos congelados, as métricas observadas e a
identificação de julgamentos humanos não são reescritos retroativamente.
Métricas de fatores e Recall@K somente serão publicadas se houver anotações
efetivamente realizadas e com sua origem IA identificada.

## Resultado executado

O subagente concluiu 54 análises e 216 notas, com justificativas e manifesto.
Seu [parecer científico](ai-specialist-review-v1.md) é favorável com ressalvas
ao uso didático do processo. Quatro análises receberam nota 2 em todas as
dimensões na avaliação de IA. Foram apontados fatores que representam ações
corretivas/consequências, perda de atribuição e abstenções indevidas.

A [concordância IA–IA](ai-agreement-v1.md) não demonstrou os critérios do
piloto. Em confirmação houve apenas cinco pares numéricos por dimensão,
abaixo dos dez exigidos. O juiz teve 13 saídas inválidas e um limite de contexto,
conservados nos artefatos. Notas não avaliáveis adicionais também reduziram
a cobertura. O juiz continua sem qualificação para selecionar versões.

Os resultados foram reproduzidos duas vezes com manifestos idênticos e as
oito matrizes/concordâncias/kappas foram recomputadas por aritmética separada.
Validação integrada: 354 testes passaram em 27,71 s, Ruff, compileall e pip check.
Os arquivos humanos originais permanecem vazios e preservados. A referência de
IA não produziu anotações de fatores/conceitos ou dos 1.080 pares de Recall@K.

O uso de tokens e o custo de hospedagem do subagente não foram informados pelo
host; permanecem não medidos. O subtotal da API Ollama local não inclui esse
trabalho e não será apresentado como custo total da avaliação por IA.
