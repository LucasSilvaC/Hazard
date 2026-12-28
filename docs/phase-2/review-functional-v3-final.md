# Revisão independente da continuação funcional v3

**Veredicto final: Sound with caveats — favorável ao fechamento técnico e funcional de pesquisa da fase 2.** A capacidade limitada de classificar e extrair circunstâncias relatadas foi demonstrada em execução real; os 418 resultados, a comparação e a preservação foram auditados independentemente. Cobertura **18/418 (4,31%)**, macro F1 **0,017193991690635985**, desempenho inferior aos dois baselines e erros semânticos conhecidos impedem qualquer aprovação operacional ou afirmação de qualidade geral.

Revisão em contexto independente, em 26/12/2026, com `scientific-review`,
`security-audit` e `architect-review`. O revisor escreve somente este documento e
[audit_functional_v3.py](../../apps/ai-worker/scripts/audit_functional_v3.py).
Não executa inferência, altera fontes produtivas, dados, protocolo ou resultados.
Gates de dados, ML e avaliação em profundidade full, limitados a fechamento de
pesquisa. Não há julgamento especializado, aprovação operacional ou aceite de ADR.

## Conferência inicial após a interrupção

| Verificação executada | Resultado |
| --- | --- |
| Candidata 2 preservada | Três linhas JSON completas, com newline final; ACNs 1000034, 1000414 e 1000891; três `completed`. Lote parcial, não sete casos. SHA-256 `a47a319d47cfb2ebe58d69c27ca273631adc6270c9194aca37d6776195e06185`. |
| Versão da candidata 2 | Os três resultados declaram prompt SHA-256 `ca3f162c4136c26f9f050dec3eb6f32c950016f0a954c8959d6bd2f288ccd1f1`. O `inference.py` do snapshot tem SHA-256 `89922c7977f2b9bdc906cf18bf3cbf66106af5a55bcb8ddb4decb422362227ca`; a fonte corrente extrativa tem `4a60d549ef0dd52f98c943cc281f202e3bfa7f557c9d46137a53b37949918901`. Retomada com a fonte corrente misturaria prompts e deve ser recusada. |
| Trilha e evidências da candidata 2 | Nove vizinhos com identidades e exclusões conferidas; cinco respostas brutas com hashes corretos; 14 trechos publicados presentes nas narrativas. Seis fatores publicados, zero statements extrativos. O fato de os trechos existirem não demonstra suporte semântico. |
| Testes independentes | `pytest apps/ai-worker/tests/test_provider.py apps/ai-worker/tests/test_graph.py apps/ai-worker/tests/test_contracts.py apps/ai-worker/tests/test_retrieval.py -q`, com `PYTHONPATH=evaluation`: **86 passaram em 7,39 s**. Sem inferência adicional. |
| Preservação | Auditoria própria conferiu **16/16 arquivos protegidos** e **10/10 hashes de fontes/configuração do baseline**, sem alteração. |
| Auditoria executável | Executada contra candidata 2, saída `.runtime/audit-candidate2-resumed-session.json`. Ruff do script: **passou**. |

A leitura das três narrativas e publicações confirma o achado semântico de
1000034: `we missed the part about being modified for winglet aircraft.` relata
falha de percepção, enquanto os fatores dizem que o catálogo não indicava o
requisito. Essa inferência não é estabelecida pela citação. A candidata parcial
permanece evidência negativa de fidelidade, mesmo tendo três publicações
mecanicamente válidas. Em 1000414, a classificação Documentation tem suporte no
pedido de revisão do manual, mas o fator resume uma ação corretiva proposta. Em
1000891, a narrativa relata falha de verificação e confusão na integração dos
sistemas; a classificação Documentation é uma interpretação, sem validação
especializada. Nenhum rótulo de calibração foi utilizado para estas observações.

## Fronteiras de implementação

Leitura de contratos, validadores, grafo, provider, corpus, recuperação, batch,
CLI, protocolo, ADRs 0003/0004/0005 e revisões anteriores sustenta as seguintes
afirmações de implementação, também cobertas nos testes independentes:

- `OllamaInference.generate` projeta somente narrativa atual e narrativas
  recuperadas como dados. Instruções, taxonomia e schema interno não projetam
  identidade externa. A identidade é anexada após validação do contrato interno.
- A correção escolhe instruções constantes por whitelist de códigos. Saída
  anterior, mensagens arbitrárias, paths e metadados não são reenviados ao modelo.
- O schema interno limita cinco fatores; excedentes são rejeitados integralmente.
  Os validadores externos e as condições de publicação não foram flexibilizados.
- Ambiguidade, insuficiência e incertezas pendentes impedem publicação; falha
  técnica tem estado próprio. `output_limit` preserva conteúdo/uso disponíveis,
  mantendo a falha e a publicação nula.
- A recuperação elimina próprio ID, grupos relacionados e hash narrativo idêntico
  antes do top-k. Teste reservado é rejeitado por ID e grupo. Índice e corpus têm
  validação de hashes e identidade; não há embedding de labels ou sinopses.
- Transporte usa HTTP loopback e verifica modelos locais/digests. Não há caminho
  de implantação, persistência operacional ou registro de revisão humana nesta
  continuação. O timeout por requisição não garante cancelamento remoto ou
  execução exatamente uma vez após interrupção.

`freeze_functional.py` registra protocolo, configuração, ambiente, fontes e
snapshot antes de criar o arquivo de resultados. `verify_functional.py` verifica
preservação e validade mecânica. A homogeneidade declarada do JSONL, isoladamente,
não prova vínculo com o congelamento. A auditoria independente acrescenta
confronto direto com protocolo/snapshot e recomputação das métricas sem reutilizar
as funções de pontuação do projeto. O congelamento e a execução ainda precisam
ser conferidos para emitir veredicto final.

## Limitações que acompanham qualquer conclusão

O benchmark mede concordância com problema principal histórico numa população
selecionada de relatos voluntários. A calibração já foi observada anteriormente;
o novo resultado será descritivo de desenvolvimento, sem independência final.
Testes sintéticos verificam controle de fluxo e contratos, não fidelidade dos
fatores. Extração literal reduz oportunidade de paráfrase indevida, mas seleção
de um trecho ainda pode retirar contexto ou confundir resultado e circunstância.
Não há métrica especializada de fatores, Recall@K, juiz calibrado ou evidência de
aptidão operacional. Semente fixa e temperatura zero não tornam a execução
reprodutível bit a bit em outro hardware/servidor.

## Pendências registradas antes do lote

Naquele momento, permaneciam pendentes: candidata final nos sete casos predefinidos, congelamento anterior ao
lote, todos os 418 estados homogêneos, métricas e matriz recompostas, exemplos
predefinidos incluindo negativos, preservação final e documentação coerente.

## Parecer independente de desenvolvimento antes do congelamento

**Favorável com ressalvas ao congelamento da candidata 5; sem veredicto final de
fechamento da fase.** O critério previamente definido de demonstração funcional
real é atendido de forma limitada: 1000034 publica classificação e contém um
fator contribuinte fiel ao relato. Não há limiar percentual de cobertura,
exigência de superar o baseline ou promessa de ausência de erros semânticos no
protocolo. A ressalva abaixo precisa acompanhar a demonstração; não cabe
substituí-la por alegação de fidelidade global.

A candidata 4, Qwen3 4B e prompt v3 extrativo, terminou com sete revisões e zero
falhas técnicas. A auditoria independente conferiu 21 vizinhos, oito respostas
brutas e uma correção; SHA-256
`0d2a77b4197d3445861742f5b6f0cd120fcde3cdce8ac6a8a9687f3ee5c03bad`.
Nas sete respostas finais a classificação é nula; seis motivos mencionam ausência
de nome/categoria explícita, e 1001912 também confunde classificação e causa.
Isso sustenta a clarificação genérica posterior, desenvolvida sem rótulos:
atribuir uma classe apoiada nas circunstâncias não exige encontrar literalmente
o nome da classe ou certificar um código histórico indisponível. A alteração
mantém abstenção para problemas concorrentes ou narrativa insuficiente, sem
apagar incertezas na implementação.

A candidata 5 usa prompt `primary-problem-factors.v3.1`, SHA-256
`b6f1b19c67af20f9904966ee44c19dede030755efe12f5c950e03ba4e68e7526`,
e a mesma configuração 4B. Auditoria própria executada após o término:
**sete resultados, um completed, seis review_required e zero falhas técnicas**;
21 vizinhos íntegros, oito respostas brutas com hash, uma correção, quatro
evidências publicadas e dois statements extrativos. SHA-256 do JSONL
`99fd5112d8cefce7edba35aa298295a83a1806b9ae7753aff8bbb41994760d02`.
Saída de auditoria: `.runtime/audit-candidate5-resumed-session.json`.

| Caso predefinido | Resultado e conferência qualitativa sem labels |
| --- | --- |
| 1000034 | `completed`, Documentation. O pedido de revisão do IPC e a descrição da efetividade dão suporte narrativo à categoria. O fator que copia `Our Illustrated Parts Catalog (IPC) showed ...; but we missed ...` conserva a falha de percepção e não atribui inexistência da instrução ao catálogo. O outro fator copia `The IPC should be revised ...`: é ação corretiva indevidamente listada como circunstância contribuinte. |
| 1000414 | Revisão por ausência de categoria explícita, embora o texto descreva problema no manual. A clarificação não resolveu consistentemente esse erro de abstenção. Nenhum fator publicado. |
| 1000891 | Revisão menciona tanto ausência de label quanto concorrência entre documentação, peça incorreta e falha de verificação. Há circunstâncias distintas reais; sem revisão especializada não se certifica a classe principal. Nenhum fator publicado. |
| 1001912 | Revisão por falta de categoria explícita. O relato discute alerta, MEL e orientação de manutenção; o motivo fornecido continua excessivamente dependente de um nome de classe. Nenhum fator publicado. |
| 1001937 | Revisão por falta de categoria explícita, apesar da descrição dos protetores pitot e da falha de notificação. Demonstra limitação de classificação, não uma prova de ambiguidade legítima. Nenhum fator publicado. |
| 1003163 | Revisão por problemas concorrentes e causa ausente, com referências a classes que não equivalem necessariamente aos fatos relatados. Não se força determinação nem se apresenta esse motivo como semanticamente validado. Nenhum fator publicado. |
| 1711925 | Revisão após esgotar correção por `quote_not_found`. A narrativa completa de referência, 11.941 caracteres, foi preservada na entrada; a checagem literal continua bloqueando citações inexatas. Nenhum fator publicado. |

Os sete casos foram selecionados antes das respostas, todos foram considerados e
nenhum label de calibração orientou esta revisão. Os negativos não são removidos.
Há demonstração observada de capacidade de classificar e extrair uma circunstância
relatada em um caso real, junto de um erro de seleção de fator e abstenções
excessivas. Isso permite comparar a candidata fixada, sem exigir outra troca de
modelo para cumprir um limiar inexistente. Não demonstra qualidade operacional,
qualidade semântica geral ou abstenção consistentemente correta. O veredicto
final depende dos 418 resultados, preservação, métricas e documentação.

## Conferência independente do congelamento

Protocolo final e configuração lidos antes da auditoria quantitativa, durante a
execução fixa do lote. SHA-256 do manifesto
`0529e0a834e61e57b726c6d89c7fb5187542b8ffdd6cf24ce1856c11a0eeec64`.
O registro `registered_at_utc=2026-12-26T16:26:42.258636+00:00`
precede a criação do arquivo de resultados, observada pelo sistema de arquivos
às 16:26:49 UTC. O snapshot foi criado às 16:26:42 UTC. Essa cronologia observada
concorda com o requisito do script de inexistência do novo JSONL ao congelar;
não é uma certificação externa de tempo.

As **27 entradas de fontes/configuração/protocolo** têm SHA-256 idêntico no
manifesto, snapshot e árvore corrente no momento da conferência. A configuração
versionada confere integralmente com o protocolo: Qwen3 4B/digest fixado,
embeddings, servidor, contexto, saída, seed, temperatura, timeout e limites de
grafo. Os 418 IDs esperados e os três exemplos de calibração conferem com a ordem
do corpus verificado. Prompt corrente, versão e hash conferem com o manifesto.
O primeiro resultado completo foi confrontado com o congelamento para
grafo/prompt, geração, modelo/digest/servidor e índice, sem acessar o seu label
histórico ou calcular métricas parciais. A conferência integral aguarda 418.

Revalidação independente após estabilizar v3.1:

- `pytest apps/ai-worker/tests/test_provider.py apps/ai-worker/tests/test_graph.py
  apps/ai-worker/tests/test_contracts.py apps/ai-worker/tests/test_retrieval.py -q`,
  com `PYTHONPATH=evaluation`: **86 passaram em 9,94 s**.
- `python -m pytest -q` em `evaluation/`: **33 passaram em 9,87 s**.

Nenhuma inferência adicional, edição de fontes/script/configuração/protocolo ou
seleção pelos resultados parciais foi realizada nesta revisão.

## Auditoria final independente dos 418 resultados

Executado pelo revisor, sem inferência adicional:

```powershell
$env:PYTHONPATH = (Resolve-Path evaluation).Path
apps/ai-worker/.venv/Scripts/python apps/ai-worker/scripts/audit_functional_v3.py --results apps/ai-worker/.runtime/calibration-functional-v3.jsonl --protocol evaluation/experiments/asrs-maintenance-engine-functional-v3-protocol.json --score evaluation/experiments/asrs-maintenance-engine-functional-v3.json --output apps/ai-worker/.runtime/audit-functional-v3-independent-final.json
```

O comando terminou com código zero. A auditoria recompõe as métricas por contagens
próprias, sem chamar `hazard_worker.benchmark.score_predictions` nem a função de
pontuação do baseline. Confronta as predições preservadas com referências e grupos
verificados; não treina modelo nem usa o teste reservado para avaliação.

| Verificação efetivamente executada | Resultado independente |
| --- | --- |
| Completude e homogeneidade | 418 linhas completas, newline final, nenhum ID repetido ou ausente, exatamente a ordem congelada. Grafo, prompt, configuração/modelo/digest/servidor, geração e índice conferem com o protocolo. SHA-256 JSONL `202a3ff4acc6d91c6a986b57b8f852cf27521df6f138097e40d55049b18c54be`. |
| Estados | **18 completed, 400 review_required, zero technical_failure, zero ausentes**. Cobertura **0,0430622009569378**; as 400 revisões permanecem abstenções no denominador 418. |
| Trilha | 522 tentativas/respostas de inferência, 418 recuperações e 104 correções. Todas as 522 strings de resposta têm SHA-256 correto. Uso retornado e contagens de chamadas/erros conferem com o artefato. Sem erros técnicos registrados. |
| Recuperação e evidências | 1.254 vizinhos verificados contra desenvolvimento, com exclusões de próprio relato, grupo e narrativa idêntica. 137 citações publicadas conferidas por substring e offsets quando presentes. 18 publicações têm fatores: 56 fatores, dos quais 53 statements literais. A conferência não julga suporte semântico geral. |
| Fontes e preservação | 27 fontes congeladas conferem com snapshot; fontes produtivas atuais conferem. 16 arquivos protegidos e dez hashes do baseline intactos; cinco ADRs Proposed; JSONLs v1/v2 preservados. Índice verificado diretamente: 1.254 × 384, 1.252 grupos, normalizado, mesmo hash original, zero chamadas de embedding. |
| Métricas e matriz | Matriz 7 × 8, precisão/recall/F1/suportes por classe, macro F1 e accuracy coincidem com o score. Motor: **macro F1 0,017193991690635985; accuracy 0,01674641148325359 (7/418)**. As 18 publicações incluem sete concordâncias e 11 divergências históricas; não se removem abstenções. |
| Comparadores preservados | Regressão: macro F1 **0,3090702813343307**, accuracy **0,44976076555023925**. Majoritária: macro F1 **0,07282913165266106**, accuracy **0,34210526315789475**. Diferenças de macro F1 motor − regressão **−0,2918762896436947** e motor − majoritária **−0,05563513996202507**. Sem alegação de superioridade ou teste estatístico de generalização. |

F1 do motor por classe, na ordem fixa: Human Factors **0,053691275167785234**;
Aircraft **0,06666666666666667**; Procedure, Company Policy, Documentation, Parts
and Tools e Other Operations **zero**. Suportes 143, 84, 99, 27, 37, 22 e 6,
somando 418. Esses valores explicitam a insuficiência do desempenho agregado.

### Exemplos predefinidos e limites semânticos

Conferidos os dez exemplos de [examples-functional-v3.md](examples-functional-v3.md)
contra os JSONLs. Os sete de desenvolvimento estão examinados acima. Os três de
calibração são todos negativos e permanecem apresentados: 1000806 termina por
`offset_mismatch` e correções esgotadas; 1001400 e 1003311 por ambiguidade declarada
com exigência indevida de categoria explícita. A leitura das três narrativas
confirma circunstâncias classificáveis, mas não certifica a classe histórica nem
torna esses motivos uma demonstração de abstenção semanticamente correta.

O erro de ação corretiva em 1000034 continua conhecido. Além disso, os três
statements não extrativos publicados pertencem a 1796355: `right wing tip damage`,
`right flap damage` e `right side rear door step damage`. A evidência descreve os
danos conhecidos no relato; são desfechos selecionados como fatores e violam a
instrução extrativa. A mecânica de evidências não detecta esse erro de seleção.
Não foi calculada precisão semântica por amostra especializada nem se afirma que
os demais 53 statements estejam todos adequadamente contextualizados.

### Decisão sustentada

Os critérios de integração, fronteira narrativa, validação literal, controle de
fluxo, abstenção preservada, demonstração real limitada de classificação/fator,
comparação completa com denominador integral, rastreabilidade e preservação foram
demonstrados. A regressão independente da fase 1 e os 86 testes de fronteira
passaram após estabilizar o prompt; as fontes produtivas seguem idênticas ao
congelamento. O resultado é utilizável como fechamento de pesquisa reproduzível,
com os negativos e limitações documentados. Não se altera o critério para exigir
um ganho ou percentual inexistente, nem se usa a cobertura positiva para afirmar
qualidade útil numa fila operacional.

**Sound with caveats para esse escopo de pesquisa.** A baixa cobertura, as 11
divergências entre publicações e alvos históricos, a classificação inconsistente,
as ações corretivas/desfechos extraídos como fatores e a falta de avaliação
especializada acompanham obrigatoriamente a conclusão. Qualidade semântica geral,
causalidade, Recall@K, robustez operacional e aprovação dos ADRs continuam sem
demonstração. O teste final de 417 casos permanece reservado. Nenhuma inferência,
reexecução seletiva ou ajuste de configuração foi realizado pelo revisor.
