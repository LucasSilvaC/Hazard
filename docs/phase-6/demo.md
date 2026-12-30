# Demonstração sintética reproduzível

Esta demonstração exercita o produto local: importação → agendamento → worker
Python e PostgreSQL reais → análise/evidência → registro de revisão → Overview
e AI Operations. O provedor `hazard_synthetic`, modelo `deterministic.v1`, usa
uma regra fixa. Não há inferência de modelo, chamadas pagas, avaliação de
especialista ou aprovação operacional.

## Origem e condição de uso

O [manifesto](../../apps/ai-worker/examples/presentation/manifest.json) identifica
duas narrativas fictícias originais, escritas para esta apresentação, com uso e
modificação permitidos em demonstrações e testes do Hazard. Não foram extraídas
do ASRS, de ocorrências reais ou das partições de pesquisa. Os números ACN são
identificadores fictícios escolhidos para esta base local; não se alega que a
fonte ASRS reserve esses números. O endpoint existente `/v1/imports/asrs` é
reutilizado como adaptador de importação; seu nome não transforma as entradas
em relatos da fonte oficial. Use uma base exclusiva de apresentação.

Cada narrativa começa com `SINTÉTICO` para manter a condição visível na interface.
`source_revision` e `narrative_version` são `synthetic-presentation.v1`. O manifesto
preserva o texto UTF-8, SHA-256, grupo, origem e resultado técnico esperado.
Não há licença de terceiros necessária para essas narrativas originais. A condição
de uso cobre este material, sem alterar licenças de código ou dos dados de pesquisa.

| Caso | ACN fictício | report_id | Resultado da regra |
| --- | --- | --- | --- |
| Conclusão | `99006001` | `phase6-demo-completed` | `completed`, Aircraft, citação literal `fecho` |
| Ambiguidade | `99006002` | `phase6-demo-ambiguous` | `review_required`, motivos `ambiguous` e `synthetic_profile`, sem publicação |

Os grupos são os respectivos `report_id` acrescidos de `-group`. Não há casos
semelhantes porque o recuperador desse perfil é vazio. Fatores e relevância
semântica não são demonstrados. A regra preexistente reconhece `fecho` ou
`panel fasteners`; texto sem essas expressões segue para revisão. Os resultados
esperados são oráculos de teste de integração, sem representar rótulos de referência
especializados ou qualidade preditiva.

## Preparação pelo comando

Inicie o stack conforme [operação local](operations.md), com o worker no perfil
`deterministic.v1`. Na raiz, usando o ambiente Python instalado do projeto:

```powershell
$python = (Resolve-Path apps/ai-worker/.venv/Scripts/python.exe).Path
& $python -m hazard_ops.presentation fixture
& $python -m hazard_ops.presentation prepare --base-url http://127.0.0.1:8181
& $python -m hazard_ops.presentation prepare --base-url http://127.0.0.1:8181
& $python -m hazard_ops.presentation verify --base-url http://127.0.0.1:8181 --wait-seconds 30
```

`fixture` imprime o manifesto reproduzível. `prepare` importa as duas entradas
exatas e agenda o perfil fixo, usando exclusivamente a API. Reexecuções retornam
os mesmos IDs de relato/job, sem criar narrativas, jobs ou análises adicionais.
O estado do job pode avançar entre chamadas. Uma identidade conflitante retorna
erro; o comando não substitui nem apaga o conteúdo preexistente. Não cria revisões.

Os comandos aceitam apenas origem HTTP em IP loopback explícito, sem credenciais,
query, fragmento ou prefixo de caminho. Proxies de ambiente e redirects estão
desabilitados. Nenhum comando seleciona outro perfil ou consulta o corpus ASRS.

`verify` faz somente leituras. Confere a narrativa e sua origem exatas, uma única
identidade de job desse perfil/versão, identidade da análise, provedor sintético,
estado predefinido, evidência literal e encaminhamento por ambiguidade. Também
consulta Overview e AI Operations. Código 0 significa que esses controles técnicos
passaram; código 1 indica fluxo incompleto ou erro. O limite opcional de espera é
finito, entre 0 e 60 segundos. Falhas HTTP e conflitos retornam erro explícito.

## Roteiro completo pela interface

Para evidenciar também a importação e o agendamento no navegador, comece com base
de apresentação vazia e execute esta seção **antes** de `prepare`. Use os dois
payloads fixos [completed.json](../../apps/ai-worker/examples/presentation/completed.json)
e [ambiguous.json](../../apps/ai-worker/examples/presentation/ambiguous.json).

1. Abra `http://127.0.0.1:8180/overview`. Confirme os indicadores vazios.
2. Abra **Incidents → Importar relato**. Preencha ACN, origem, report_id,
   group_id, versão e narrativa com os campos do payload `completed.json`.
   O formulário calcula o SHA-256; mantenha o texto exato. Selecione
   `deterministic.v1` e importe com agendamento. Registre o job e aguarde `succeeded`.
3. Inspecione o incidente. A narrativa começa com `SINTÉTICO`. A análise original
   é `completed`/Aircraft, tem a citação literal `fecho` e identifica o provedor
   sintético. Evidência semântica permanece `not_assessed`.
4. Repita a importação/agendamento para `ambiguous.json`. Confirme `succeeded`
   no job e `review_required` na análise. São estados de camadas diferentes:
   o processamento terminou, mas o motor não publicou uma conclusão. A análise
   preserva os motivos de ambiguidade.
5. Execute `verify` e guarde os `analysis_version` e `original_result_sha256`
   de ambos os casos. Esses hashes permitem conferir que a revisão não reescreve
   o resultado original.
6. Abra **Review Queue**. Para o caso concluído, registre uma aprovação ilustrativa;
   para o ambíguo, registre uma rejeição ilustrativa da possibilidade de concluir
   com o texto disponível. Use `automation.presentation` como identificação
   quando a interação for conduzida por automação e a justificativa
   `Simulação automatizada de registro de revisão; sem avaliação humana especializada.`
   Não atribua esses registros a uma pessoa ou a um especialista. Uma execução por
   revisor real deve usar a identificação e a justificativa efetivas desse revisor.
7. Confirme na visualização de revisados e no histórico de cada incidente que
   a decisão está em registro separado, com versão, identificação e justificativa.
   A análise ambígua continua sem publicação; a revisão não altera seu status.
8. Volte a **Overview**. Em base exclusiva, espere 2 relatos, 2 análises,
   1 conclusão original, 1 encaminhamento, 2 análises revisadas e 0 pendências.
   As decisões aprovadas/rejeitadas são registros ilustrativos separados dos
   resultados do motor.
9. Abra **AI Operations**, filtrando `deterministic.v1`. Confira os jobs concluídos,
   resultados original concluído/encaminhado, chamadas settled, cache e versões.
   Os valores monetários do ledger desse perfil são fictícios, não cobrança
   realizada, custo de modelo ou custo total do ambiente.
10. Execute `prepare` duas vezes e a verificação final. Confirme os mesmos IDs,
    hashes originais, contagens de relatos/jobs/análises e registros de revisão.
    Preparar novamente não registra revisões adicionais.

```powershell
& $python -m hazard_ops.presentation verify --base-url http://127.0.0.1:8181 --require-reviews
```

`--require-reviews` exige a presença de pelo menos um registro por análise; não
qualifica esse registro como avaliação humana especializada nem aceita seu mérito.
Os agregados retornados abrangem toda a base local. Com outros dados presentes,
os totais podem exceder dois: a verificação de identidade/evidência continua
restrita aos dois casos e os agregados são conferidos por limites inferiores.

## Evidência e limite de validação

Os testes unitários verificam estabilidade e correspondência do manifesto e dos
payloads, hashes UTF-8, declaração sintética e recusa de destinos externos ou espera
ilimitada. A integração em PostgreSQL descartável exercita API Go e processos
reais do worker: reexecução idempotente, conclusão, encaminhamento, registros de
revisão identificados como automação, atualização dos dois painéis e preservação
da análise original. Outro teste verifica conflito sem substituição de narrativa.

Os testes de revisão são simulações de persistência, não avaliação de especialistas.
A validação visual em navegador e a execução integrada final são registradas em
[execution.md](execution.md) pelo coordenador, com os resultados efetivamente
observados. Uma suíte HTTP isolada não substitui a validação no navegador.

Os dados sintéticos não participam de seleção/calibração de modelos, benchmarks
reais ou dos 417 relatos do teste reservado. A demonstração completa do fluxo
não demonstra qualidade do motor nem autoriza uso operacional.
