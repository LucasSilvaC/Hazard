# Fase 3 — avaliações e FinOps independentes

## Continuação integral autorizada

O pedido de executar `prompt-complete.md` amplia a janela anterior: conferir
preservação/baseline; registrar [protocolo específico](experiment-local-v1.md);
reutilizar baseline/v3 compatíveis; executar chamada única e grafo controlado na
mesma coorte418; preparar e executar juiz local; obter revisão especializada;
reproduzir relatórios e revisar. O [registro atual](continuation-local-v1.md)
separa execução iniciada, evidência validada e dependências humanas reais.
O escopo histórico abaixo permanece como registro da entrega anterior.

## Atualização de situação — 27/12/2026

A fase 2 foi **encerrada para pesquisa**, com revisão independente favorável com
ressalvas. O v3 processou 418/418 relatos: 18 publicações (4,31%), 400 revisões e
zero falhas técnicas. Macro F1 0,017194, inferior ao baseline 0,309070; accuracy
7/418. Isso demonstra funcionamento limitado, sem aprovação operacional.
A [auditoria final](../phase-2/review-functional-v3-final.md) conferiu resultados,
métricas e preservação. Os 417 relatos do teste final continuam reservados e os
cinco ADRs continuam Proposed.

O fechamento/auditoria do v3 deixou de ser dependência pendente. A fase 3 permanece
aberta: falta executar o protocolo comparativo, obter avaliações especializadas e
confirmar a calibração do juiz. O [checklist de fechamento](completion.md) separa
essas entregas das responsabilidades da fase 4. Esta atualização documental não
registra nova execução, autorização de gasto ou aceite de ADR.

Escopo autorizado em 26/12/2026: implementar tudo que pode ser validado sem o
fechamento funcional da fase 2. O pacote local `hazard_ops` fica separado de
`hazard_worker`: fontes, configurações, contratos, protocolo e resultados
congelados do experimento v3 não são alterados. Nenhuma inferência real nova,
chamada paga, migração ou implantação faz parte desta execução.

## Entregas e critérios

1. Avaliação determinística de resultados fornecidos explicitamente: identidade,
   esquema, citações, sete classes fixas, estados e abstenções no denominador
   completo. Recusar duplicatas, mistura de configurações e referências divergentes.
2. Telemetria local derivada de resultados: correlação por execução, versões por
   impressão digital, latência das operações medidas, tokens conhecidos, falhas,
   correções e lacunas de uso. Excluir narrativas, respostas, motivos livres e
   credenciais das exportações.
3. Orçamento local em memória: reservar antes da chamada de forma atômica entre
   threads, conciliar consumo conhecido e reter reserva quando o consumo for
   desconhecido. Bloquear chamadas sem saldo, inclusive retries e correções.
   Preços e teto são entradas explícitas; valores de teste são fictícios.
4. Cache local versionado: invalidar por relato, configuração, contexto e correção;
   não reutilizar falhas. Encaminhar interrupção por saldo para revisão por um
   adaptador externo ao grafo congelado.
5. Avaliação de nível 2 preparada: rubrica e formulários vinculados às versões,
   avaliador de concordância humano/juiz sobre julgamentos fornecidos, cobertura e
   casos indefinidos explícitos. Não executar juiz nem inventar anotações ou limiares.
6. Comparação offline sobre a mesma coorte: recusar referências incompatíveis e
   manter qualidade, cobertura, latência e custo com seus respectivos escopos.
7. CLI e demonstração sintética reproduzível, sem serviços externos.

## Execução e validação

Baseline anterior às mudanças: 156 testes passaram (worker e avaliação juntos).
TDD nas interfaces novas; testes de concorrência, saldo insuficiente, consumo
desconhecido, invalidação, evidência inválida, abstenções, concordância e CLI.
Executar regressão do worker/fase 1, Ruff, compileall, pip check, comandos offline
e conferência dos hashes do congelamento. Revisão de segurança focada em reserva,
validação de arquivos e vazamento de conteúdo pela telemetria.

Responsabilidades de escrita: FinOps em `hazard_ops/finops.py` e seu teste;
avaliações em `hazard_ops/evaluation.py` e seu teste; executor principal nos demais
arquivos novos, integração e documentação. Dados e fontes da fase 2 são somente leitura.

## Dependências que continuam abertas

Benchmark definitivo do motor, comparação real das alternativas, critérios de
release, preços/tetos aprovados, serviço de telemetria e provedor pago dependem de
evidência ou decisões posteriores. Julgamentos humanos são necessários para
calibrar o juiz e medir semântica/relevância. Os ADRs continuam Proposed. O ledger
e cache são locais ao processo; coordenação distribuída e recuperação após queda
pertencem à integração com a persistência/fila, não são garantias desta entrega.
