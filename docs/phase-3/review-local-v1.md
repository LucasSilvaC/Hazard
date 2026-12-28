# Revisão da continuação local da fase 3

**Veredicto: Needs revision para o fechamento de pesquisa.** O achado de
proveniência dos novos braços foi corrigido e confirmado em nova conferência.
A execução parcial
e o pacote de anotação são utilizáveis com as ressalvas abaixo; ainda não há
benchmark novo completo, revisão humana ou calibração confirmada. A ausência
dessas evidências não é suprida pelos testes de infraestrutura.

Revisão em contexto separado em 27/12/2026, com `scientific-review` e lente de
segurança proporcional. Foram lidos `phase3_local.py`, `phase3_reviews.py`,
`phase3_judge.py`, `phase3_report.py`, `single_call.py`, `judge_runner.py`,
[protocolo específico](experiment-local-v1.md) e [instruções humanas](human-review-local-v1.md).
Não foram lidos `.env`, narrativas ou rótulos do teste reservado. Nenhuma chamada
de modelo foi feita pelo revisor. O revisor implementou anteriormente
`judge_runner.py`: a conferência desse módulo não constitui uma segunda autoria
independente. Os demais scripts foram produzidos pelo executor principal.

Gates de dados, ML, avaliação e integridade aplicados à comparação descritiva.
Requisitos de avaliação especializada e uso operacional permanecem sem evidência;
não foram declarados aprovados. Segurança concentrou-se em destino local,
projeção de dados, conservação dos artefatos e vinculação dos julgamentos.

## Achados que precisam acompanhar a entrega

| # | Prioridade | Achado e evidência | Ação necessária |
| --- | --- | --- | --- |
| 1 | Corrigido e verificado | A versão inicial de `phase3_report.py` aceitava configuração homogênea incompatível com o protocolo. Agora `validate_frozen_provenance`, `planned_provenances` e `registered_provenance` vinculam o v3 ao congelamento, derivam as configurações planejadas e verificam resultados e todos os registros de início, incluindo retomadas e hashes do protocolo. | Repeti o experimento exclusivamente em memória: `WRONG-PROTOCOL-IN-MEMORY` foi recusado com `Result provenance differs from registered experiment`. Os 24 testes de regressão de proveniência passaram. Não foi detectada mistura real nos resultados anteriores. |
| 2 | Ressalva de reprodução parcial | `snapshot_results` registra bytes e hash do prefixo completo consumido e identifica cauda incompleta. Como a origem continua crescendo, uma nova execução padrão lê outro prefixo. O hash identifica o material consumido, mas o comando não recupera automaticamente aquele prefixo. | Para reproduzir uma fotografia parcial, conservar os prefixos exatos em artefato privado ou oferecer reprodução pelo limite de bytes registrado. Alternativamente, reproduzir e publicar o relatório definitivo somente depois de estabilizar os JSONLs. Não apresentar fotografias diferentes como reprodução idêntica. |
| 3 | Ressalva explicitada | O protocolo do juiz declara compartilhamento do servidor com o benchmark; os três processos novos disputam o mesmo serviço local. O v3 preservado não é contemporâneo. A lista `LIMITATIONS` do relatório agora declara também a contenção dos novos braços e juiz. | Conservar essa ressalva nos relatórios finais; não atribuir diferenças de latência exclusivamente ao controle de custo ou à orquestração. |
| 4 | Lacuna de ambiente | O protocolo executável registra Python/plataforma, pins e configurações. A caracterização prévia de CPU/GPU/RAM não está em seus campos. Custo de hardware/energia permanece não medido. | Acrescentar inventário observado ao registro de execução com sua data; distinguir coleta posterior de configuração registrada antes das chamadas. Não inventar medição de energia nem tratar API gratuita como custo total zero. |
| 5 | Bloqueador de fechamento, não de continuação local | As listas humanas estão vazias. A proposta de confirmação tem apenas 12 publicações e pode não alcançar dez pares numéricos ou kappa definido por dimensão. A amostra é enriquecida por estado. | Obter notas especializadas independentes e referências de fatores/relevância. Manter pendência se critérios falharem; não extrapolar taxa de aceite para 418 relatos nem relaxar limiares depois das notas. |
| 6 | Corrigido e verificado | A versão inicial de `phase3_judge_report.report` aceitava partições desconhecidas nas contagens e declarava completude apenas pela quantidade de linhas. Agora regenera tarefas do pacote congelado, confere hashes e fontes registradas, valida o conjunto de identidades por partição e vincula as quatro notas de sucesso à mesma análise/configuração. Falhas não podem conter notas. | Correção feita pelo revisor com TDD: 19 testes passaram; Ruff e compileall passaram. `complete` exige exatamente as 54 identidades registradas; subconjuntos válidos permanecem `partial`. Não foi observada corrupção real dos resultados. |

O achado anterior de `review_id` não vincular o conteúdo integral da análise foi
mitigado neste pacote novo por hashes dos formulários completos,
`analysis_bindings`, suplemento de vizinhos e `task_sha256`. Os formulários v1
históricos continuam intactos; a garantia depende de conservar e verificar o
manifesto do pacote junto deles. Não é uma assinatura contra adulteração de todo
o conjunto por alguém que controla os arquivos.

## Evidências verificadas

Conferência offline, sem inferência:

- Todos os hashes correntes em `protocol.json`, seções `protected`, `sources`
  e `inputs`, coincidiram. As cópias de baseline e v3 permanecem preservadas.
- Todos os arquivos do manifesto do pacote de revisão coincidiram com seus hashes;
  os 54 `analysis_bindings` coincidiram com os formulários completos.
- Ajuste: 18 formulários; confirmação: 36 formulários. Interseção de grupos
  entre partições: zero. Julgamentos humanos observados: zero.
- Fotografia observada durante execução: grafo controlado com sete resultados,
  todos `review_required`; chamada única com um resultado, `review_required`.
  Nenhum desses números representa conclusão dos novos braços de 418 casos.
- Nas linhas novas dessa fotografia, grafo/configuração/prompt/modelo/índice
  coincidiram integralmente com a proveniência dos respectivos arquivos `start`.
- `git check-ignore .env` reconheceu a regra `/.env`, sem leitura do conteúdo.

Hashes dos prefixos dessa fotografia local, úteis somente para identificá-la:

| Origem | Registros completos | SHA-256 |
| --- | ---: | --- |
| `budget.jsonl` | 7 | `411a6e7a1193c91de89bc6a1c18a88ec186187b4ad1375c3282e4a1e57573fc8` |
| `single.jsonl` | 1 | `56a20f33f1005ced2a3b75fc503a048ad9df08bb7f2f8edb9ee77d2f9ea1c863` |

Os arquivos podem ter avançado após essa leitura; esses hashes não são anunciados
como hashes finais. Não foram recalculadas métricas de qualidade de prefixos para
selecionar modelo ou repetir casos negativos.

Recomputação independente do artefato histórico de predições, sem o scorer do
projeto: baseline com 188/418 acertos e macro F1 `0.3090702813343307`; v3 com
7/418 acertos e macro F1 `0.017193991690635985`. Estados v3: 18 `completed`,
400 `review_required`. O resultado negativo permanece explícito; não há
superioridade do v3 frente ao baseline.

Validação direcionada efetivamente executada pelo revisor:

```powershell
$env:PYTHONPATH = 'apps/ai-worker;evaluation'
& apps/ai-worker/.venv/Scripts/python.exe -m pytest apps/ai-worker/tests/test_ops_single_call.py apps/ai-worker/tests/test_ops_judge_runner.py -q
```

Resultado: **23 testes passaram em 1,49 s**. A janela de implementação anterior
do juiz também executou Ruff e compileall nos dois arquivos próprios, com sucesso.
Esta revisão não substitui a regressão integrada, Ruff dos demais scripts,
`pip check`, links ou preservação final a cargo da execução principal.

Após a correção do achado 1, foi executado adicionalmente:

```powershell
& apps/ai-worker/.venv/Scripts/python.exe -m pytest apps/ai-worker/tests/test_ops_experiment_report.py -q
```

Resultado independente: **24 testes passaram em 1,96 s**. Também foi repetida a
alteração exclusivamente em memória do prompt de todas as linhas `single`;
`build_reports` recusou a proveniência divergente antes de produzir relatórios.
O executor principal informou regressão integrada com 309 testes, Ruff,
compileall e pip check aprovados; essa suíte completa não foi repetida pelo
revisor. A leitura rápida do observador confirma que ele conserva
`phase_closed=False`, aguarda ambos os JSONLs com 418 linhas e registros de fim,
e tenta duas reproduções iguais depois da estabilização. Essas reproduções
planejadas ainda não são evidência de execução bem-sucedida.

Nova fotografia apenas de estado, de `live-status.json` às
`2026-12-27T18:51:19.579444+00:00`: chamada única 17/418, grafo controlado 18/418,
juiz ainda não terminado. A fotografia de hashes anterior continua identificando
somente os prefixos observados naquela leitura; não foi substituída por hash
final nem usada para selecionar configurações.

## Interpretação permitida

O protocolo fixa uma passagem completa, mesma coorte e sete classes, novas
identidades, API exclusivamente local gratuita e ausência de retreino do baseline.
A chamada única não recupera vizinhos nem repete chamadas; o grafo controlado
integra efetivamente o adaptador de orçamento e cache. Limites monetários zero
com preços zero não demonstram economia: os testes positivos de saldo e reserva
são evidência separada de controle. Hardware, energia, embeddings e juiz têm
escopos distintos e lacunas declaradas.

O juiz recebe projeção sem identidades externas ou referências históricas;
narrativas e respostas são dados não confiáveis. Suplementos de vizinhos são
conferidos por identidade/hash e mantidos localmente. Uso/saída de falhas são
preservados quando observados. Esses mecanismos não demonstram imunidade à
injeção de prompt nem competência semântica do juiz. O mesmo modelo do gerador
introduz possível autopreferência.

Os critérios de aceite e concordância do piloto foram aprovados explicitamente
pelo usuário durante esta execução, conforme [decisão registrada](decisions-local-v1.md).
Os valores já estavam fixados antes das chamadas e não foram alterados após
notas. O usuário também confirmou que ainda não há especialista disponível.
A aprovação dos critérios não demonstra calibração nem autoriza seleção por
juiz não calibrado. Execução antecipada das tarefas de ambas
as partições, sem notas humanas, continua sendo piloto com prompt fixado. Não
equivale a confirmação independente de um juiz ajustado. Uma alteração posterior
precisa de nova versão e material de confirmação ainda não usado para ajuste.

Critério de aceite é condicional à recuperação: fidelidade, sustentação e
incerteza com nota 2; relevância com nota 2 quando aplicável. Nenhuma análise
está aceita por humano. Fatores, Recall@3, custo por análise aceita e concordância
humano/juiz permanecem indisponíveis. API estimada zero não transforma essas
razões em zero. A fase 3 permanece aberta, sem aprovação operacional ou aceite
implícito dos ADRs.

## Registro posterior da correção do relatório do juiz

O revisor corrigiu o achado 6 em `phase3_judge_report.py` e acrescentou
`test_ops_judge_report.py`. Essa parte passou a ser implementação do próprio
revisor, não uma auditoria por segunda autoria. Os ciclos red/green reproduziram
aceitação de partição desconhecida, tarefa alterada com hash consistente, notas
vinculadas a outra análise conhecida e fontes divergentes; após as correções,
todos esses casos são recusados antes de publicar o relatório.

Validação efetivamente executada pelo revisor: **19 testes passaram em 3,81 s**,
Ruff passou e compileall passou nos dois arquivos dessa correção. A regressão de
proveniência do comparador permanece confirmada separadamente pelos 24 testes
registrados acima; sua história não foi substituída por esta correção.

O executor principal informou uma execução real **offline** do relatório
corrigido sobre 25/54 respostas observadas: estado `partial`, quatro erros,
`calibration_status=not_established`. Essa execução foi verificada pelo executor
principal, não repetida pelo revisor. Não é nova inferência, não demonstra
completude do juiz e não transforma ausência de humanos em calibração.

O observador precisa carregar o módulo corrigido em processo novo; o executor
principal foi avisado sobre o vínculo importado na inicialização. Dupla
reprodução e preservação finais continuam como verificações futuras enquanto
os lotes estiverem em andamento. A fase permanece aberta: julgamentos humanos,
anotações especializadas e confirmação da calibração seguem indisponíveis.
