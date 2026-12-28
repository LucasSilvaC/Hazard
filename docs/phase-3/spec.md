# Escopo executável da fase 3 independente

Continuação autorizada pelo pedido de executar `prompt-complete.md`:
[experimento real](experiment-local-v1.md) e [evidência atual](continuation-local-v1.md).
O escopo histórico abaixo descreve apenas a janela anterior. Esta continuação
inclui comparação real, juiz e preparação especializada, mantendo os limites
de chamadas locais, preservação e dependências humanas explícitas.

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

Pedido: aplicar tudo da fase 3 que não depende do encerramento da fase 2.
O [plano](plan.md) e os [comandos](README.md) descrevem a execução local.

| Requisito | Evidência de aceite local |
| --- | --- |
| Avaliação de nível 1 | Métricas nas sete classes, identidade e citações revalidadas, ausências preservadas, coorte identificável |
| Preparação do nível 2 | Formulários/rubrica vinculados, tarefas do juiz sem referências históricas, concordância com lacunas e indefinições explícitas |
| Telemetria | Contagens, tokens, latência medida e hashes, sem exportar conteúdo livre ou credenciais |
| Estimativa de custo | Preços/moeda/versionamento explícitos, falhas incluídas, total indisponível quando faltar uso |
| Orçamento | Nenhuma nova chamada sem reserva, concorrência local atômica, consumo desconhecido retido e saldo insuficiente encaminhado |
| Cache | Validade literal e estrutural, limites de memória, configuração/entrada/contexto/correção na chave, sem reaproveitar falhas |
| Comparação | Coorte e denominador iguais, anexos de telemetria/custo vinculados às execuções e configuração |
| Preservação | Fontes/configuração/protocolo congelados do v3 intactos; sem inferência nova sobre ASRS ou teste final |

O usuário já autorizou a implementação desse recorte. Não há nova decisão de
arquitetura pública, migração, serviço pago ou alteração de contrato do worker.
Interfaces e esquemas novos são locais ao pacote de operações. Ledger e cache
não prometem durabilidade ou coordenação entre processos.

Não são critérios de aceite desta janela: desempenho real do motor, juiz calibrado,
limiares de release, comparações reais, orçamento aprovado, serviços externos ou
fechamento das fases. Essas dependências estão registradas no [protocolo](protocol.md).
