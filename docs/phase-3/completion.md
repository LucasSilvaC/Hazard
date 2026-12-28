# Checklist de fechamento da fase 3

## Fechamento do roadmap — 28/12/2026

**Entregue e encerrada para aprendizado por decisão explícita do usuário.**
Foram entregues avaliações locais, telemetria, estimativa de custos, orçamento,
cache e comparação de coortes. Testes locais verificaram o bloqueio de chamadas
sem saldo. A revisão cega por IA produziu 54 análises e 216 notas.

- Baseline TF-IDF, grafo fixo v3 e chamada única com 418 de 418 casos cada.
  O último registro local do grafo com controle de custo continha 376 de 418.
- A comparação IA–IA em confirmação obteve cinco pares numéricos por dimensão,
  abaixo dos dez exigidos pelos critérios do piloto.
- Revisão humana, referências de fatores e relevância, confirmação da calibração
  e reprodução do benchmark integral seguem pendentes para pesquisa. O custo
  por análise aceita permanece indisponível.

O checklist abaixo registra o escopo original de pesquisa. O fechamento
autorizado para aprendizado permite avançar para a Fase 4 do roadmap.

## Perfil didático autorizado pelo usuário

A [avaliação técnica por IA](ai-validation-learning-v1.md) foi entregue:
54 análises, 216 notas cegas ao juiz, justificativas e fontes científicas.
O [parecer do subagente](ai-specialist-review-v1.md) é favorável com ressalvas
para aprendizado. A [concordância IA–IA](ai-agreement-v1.md) não demonstrou os
critérios do piloto; esse resultado foi preservado. A chamada única concluiu
418 casos. O grafo controlado teve resultados parciais.

Os itens abaixo conservam a identificação da evidência originalmente exigida
para pesquisa. A nova revisão atende ao pedido didático e é identificada como
IA; notas de IA e julgamentos humanos permanecem em arquivos separados.

## Checklist original de pesquisa

Continuação real: [phase3-local.v1](experiment-local-v1.md), com
[evidência atual](continuation-local-v1.md). Protocolo e preços locais registrados;
baseline/v3 reproduzidos; dois braços e juiz iniciados. Pacote especializado
pronto. Os itens obrigatórios abaixo continuam abertos até haver resultados
completos, julgamentos reais e confirmação de calibração. Não houve redução
de critério ou fechamento implícito.

O usuário [aprovou explicitamente os critérios do piloto](decisions-local-v1.md),
sem mudar os valores registrados antes das chamadas. Ainda não há especialista
disponível; revisão humana/anotações e confirmação da calibração são bloqueadores.

Situação documental em 27/12/2026. O fechamento pretendido é de pesquisa;
aprovação operacional exige evidências adicionais. Este checklist não autoriza
gastos, envio externo de narrativas ou aceitação de ADRs.

## Concluído

- Fases 1 e 2 encerradas para pesquisa. A [auditoria final do v3](../phase-2/review-functional-v3-final.md)
  confirma 418 resultados, 18 publicações, 400 revisões, zero falhas técnicas,
  macro F1 0,017194 e accuracy 7/418, abaixo do baseline macro F1 0,309070.
- Infraestrutura local da fase 3 entregue: avaliações, telemetria, custos,
  comparação, formulários/rubrica, concordância, orçamento e cache em memória.
  O [registro histórico](execution.md) documenta 262 testes e dez comandos de CLI.
- Preservação do experimento v3 e dos 417 relatos do teste final reservado.

## Necessário para fechar

- [ ] Registrar protocolo específico antes das novas chamadas: pergunta, mesma
  coorte/grupos e hashes, alternativas, configurações, ambiente, tentativas,
  cache, critérios de aceite, tolerância de regressão e plano de avaliação.
- [ ] Definir orçamento, teto por chamada/lote e preços versionados. Para modelos
  locais, declarar cobrança de API zero e custos de hardware/energia não medidos
  quando aplicável; não apresentar custo econômico total como zero.
- [ ] Executar benchmark real de TF-IDF/regressão logística, chamada única ao
  modelo, grafo fixo e grafo com controle de custo. Reusar resultados preservados
  somente com compatibilidade comprovada; identificar novas versões separadamente.
- [ ] Publicar qualidade nas sete classes, matriz com abstenções, cobertura,
  estados, latência com escopo, tokens, lacunas e custo de todas as tentativas.
  Preservar ausências, revisões e falhas no denominador da coorte.
- [ ] Obter revisão humana especializada pela [rubrica](rubric.md). Produzir
  referências de fatores e relevância para as métricas correspondentes, com
  universo e limitações explícitos; não inventar anotações.
- [ ] Fixar critérios de calibração do juiz, separar ajuste de confirmação,
  executar julgamentos e documentar cobertura, concordância, kappa e discordâncias
  por dimensão. Confirmar os critérios em amostra independente do ajuste.
- [ ] Calcular custo por análise aceita sob critério declarado; com zero aceites
  ou consumo indeterminado, manter a razão indisponível.
- [ ] Reproduzir relatórios, verificar preservação e revisar evidências e código.
  Consolidar conclusão, ressalvas, comandos e artefatos, atualizando o roadmap.

Calibração já observada permite comparação descritiva, não confirmação final
independente. O teste final não será aberto para ajustar modelo, prompt, juiz,
orçamento ou limiar. A infraestrutura pronta, sozinha, não encerra a fase.
Se faltarem revisores ou o juiz não cumprir os critérios, registrar o impedimento;
qualquer redução do critério de saída depende de decisão explícita do usuário.

## Decisões e fronteiras

- Revisores, material de referência, critérios de aceite/calibração e orçamento
  efetivo continuam necessários. Preparar propostas concretas antes de solicitar
  decisões; executar o trabalho independente enquanto se aguarda.
- LiteLLM/Langfuse são propostas, não exigências nominais do critério de saída do
  [roadmap](../roadmap.md). Adotar ou adiar explicitamente, com justificativa,
  sem declarar integrações inexistentes ou aceitar ADRs implicitamente.
- Ledger/cache duráveis, reserva de jobs, recuperação após falha e coordenação
  entre workers pertencem à fase 4, junto da API, fila e persistência.
- CI de release, implantação e benchmark final pertencem à fase 6.

O [prompt de execução](prompt-complete.md) reúne o escopo para outra IA.
