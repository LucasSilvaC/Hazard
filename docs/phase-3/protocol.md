# Protocolo preparado para comparação futura

O protocolo genérico abaixo foi concretizado em
[phase3-local.v1](experiment-local-v1.md), registrado antes das novas chamadas.
Estado/evidência da execução em [continuação](continuation-local-v1.md).
Critérios especializados são propostas; nenhuma aprovação foi presumida.

Este documento define o que deve ser fixado antes de uma nova comparação real.
Não registra um experimento iniciado nem substitui o protocolo congelado da fase 2.

## Alternativas

Comparar as predições preservadas de TF-IDF/regressão logística, chamada única ao
modelo, grafo com modelo fixo e grafo com controle de custo. A comparação local
sintética disponível verifica a infraestrutura de dois grafos com políticas de
saldo distintas; não é esse benchmark de qualidade.

Antes da primeira nova chamada, registrar: pergunta, critérios de aceitação,
coorte/grupos e hashes, taxonomia, modelos/digests, prompts, parâmetros, índice,
limites de tentativas, tabela de preços/moeda/data, teto por chamada e por lote,
regra de cache e hardware. Registrar fontes/dependências e condições de execução.
Os ADRs permanecem Proposed até decisão explícita.

## Isolamento e denominadores

Desenvolvimento é usado para mudanças de configuração. A calibração já observada
serve a comparações descritivas, com essa limitação explícita. Não abrir o teste
final reservado para selecionar modelo, prompt, orçamento, juiz ou limiar.
Índice e contexto preservam exclusões de próprio relato, grupo e duplicatas;
rótulos históricos não entram em prompts, embeddings ou tarefas do juiz.

Comparar a mesma coorte e referências em todas as alternativas, comprovadas por
hash. Revisão, falha técnica e ausência contam como erro nas sete classes fixas.
Preservar todas as tentativas, inclusive falhas e correções. Não repetir apenas
os casos negativos nem misturar configurações dentro de uma alternativa.

## Qualidade, custo e juiz

Publicar macro F1, métricas por classe, matriz com abstenções, cobertura e estados.
Avaliar fatores somente com anotação explícita e recuperação somente com julgamentos
de relevância suficientes. Avaliar semântica pela rubrica versionada; validar a
concordância do juiz com humanos antes de usá-lo na comparação. Separar o material
de ajuste do juiz do material de confirmação.

Registrar latência com escopo, uso retornado e lacunas. Preços informados produzem
estimativas; conciliação real requer dados do provedor. Incluir custo das tentativas
falhas, retries e correções no lote. Declarar separadamente embeddings, juiz,
hardware/energia e custo de preparação quando disponíveis. Com zero aceites ou
consumo indeterminado, publicar o total conhecido e manter a razão indisponível.

Definir critério de aceite e tolerância de regressão antes do experimento real.
`completed` é validade mecânica, não aprovação especializada. Diferença descritiva
de F1 não demonstra superioridade, economia causal ou qualidade operacional.

## Fechamento pendente

O fechamento de pesquisa da fase 2 e a auditoria do v3 estão concluídos, conforme
[a revisão final](../phase-2/review-functional-v3-final.md). O resultado é limitado:
18/418 publicações, 400 revisões, zero falhas técnicas e macro F1 0,017194, inferior
ao baseline 0,309070. Não há aprovação operacional.

Continuam necessários o protocolo específico da comparação real, orçamento e
critérios previamente definidos, anotações, revisores e confirmação independente
do juiz. O [checklist de fechamento](completion.md) detalha as evidências. A ferramenta local testa bloqueio de novas
chamadas e reserva entre threads; a operação distribuída será validada com a fila
e persistência. Nenhum benchmark real novo foi executado nesta entrega.
