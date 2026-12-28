# Revisão técnica por IA — aprendizado, v1

**Veredicto: Sound with caveats para uso didático do processo de avaliação.**
O pacote permite estudar erros, rastrear evidências e comparar avaliadores;
as notas abaixo não validam segurança operacional, precisão de um especialista
humano ou calibração contra humanos. O revisor é o subagente de IA
`scientific-ai-specialist.v1`, designado explicitamente pelo usuário, sem
credencial aeronáutica ou experiência de campo comprovada.

Aplicada a skill `scientific-review`, com gates de dados, avaliação e integridade
no escopo descritivo. Não há alegação causal ou teste de superioridade.

## Base científica consultada

- A NASA ressalta que relatos ASRS são voluntários, refletem a perspectiva do
  relator, não são uma amostra aleatória da ocorrência de eventos e não são
  investigados para corroborar todas as afirmações. A avaliação verifica fidelidade
  ao relato, sem transformar seu conteúdo em fato causal comprovado.
  [NASA — caveats do ASRS, páginas2–3](https://asrs.arc.nasa.gov/docs/rpsts/ctlr.pdf).
- A FAA trata fatores humanos como interação entre capacidades/limitações humanas
  e sistemas, procedimentos, organização e ambiente. Isso orienta reconhecer
  pressão, comunicação e inspeções quando relatadas; não autoriza inserir uma
  causa ou um item do Dirty Dozen que não conste da narrativa.
  [FAA — Human Factors in Aviation Maintenance](https://www.faa.gov/about/initiatives/maintenance_hf).
- Zheng et al. documentam vieses de posição, verbosidade e preferência do juiz
  por suas próprias respostas. Seus resultados em outros benchmarks não provam
  a validade deste revisor ou do juiz local em manutenção aeronáutica.
  [Zheng et al., NeurIPS 2023](https://arxiv.org/abs/2306.05685).

## Protocolo e cegamento

Protocolo próprio registrado antes da primeira nota em
`apps/ai-worker/.runtime/phase3-local-v1/ai-specialist-v1/protocol.json`.
Foram mantidos a rubrica `hazard-review.v1`, os 54 relatos predefinidos e suas
partições:18 para ajuste e 36 para confirmação, sem selecionar por acerto.
Os limiares do piloto anteriormente aprovados não foram modificados.

Foram lidas integralmente as 54 narrativas atuais e análises publicadas. Para
vizinhos de até1.800 caracteres foi usada leitura integral; vizinhos maiores
foram examinados por extração determinística de início/fim e passagens de
sobreposição lexical, com leitura de pertinência como analogia. Essa triagem
não é validação técnica exaustiva dos vizinhos nem Recall@K. A ausência de uma
passagem no extrato não foi tratada como prova de irrelevância. Os extratos podem
omitir contexto; a nota de relevância é preliminar e essa limitação deve acompanhar
qualquer comparação posterior.

As 216 notas foram fixadas com justificativas por dimensão antes de qualquer
consulta às notas/respostas do juiz Ollama. O revisor não as consultou. Não leu
rótulos históricos, `.env` ou narrativas do teste final reservado. Após fixar as
notas, os 54 vínculos foram conferidos contra os formulários privados e seus
hashes de análise integral. Não houve novas chamadas de inferência.

## Resultados descritivos do revisor de IA

| Dimensão | Nota 0 | Nota 1 | Nota 2 | Não avaliável | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fidelidade | 1 | 6 | 11 | 36 | 54 |
| Sustentação | 6 | 6 | 6 | 36 | 54 |
| Relevância | 0 | 19 | 34 | 1 | 54 |
| Incerteza | 23 | 11 | 20 | 0 | 54 |

Os 36 resultados sem publicação recebem `not_assessable` em fidelidade e
sustentação; isso não é aprovação. Um relato sem evento concreto também não
permitiu avaliar pertinência específica dos vizinhos. Há quatro análises com
nota 2 em todas as dimensões. São quatro avaliações favoráveis deste revisor de
IA sobre uma amostra enriquecida por estado; não quatro aceites humanos nem uma
estimativa da taxa de aceite sobre 418 relatos.

## Achados e decisão suportada

| Prioridade | Achado | Evidência observada | Consequência |
| --- | --- | --- | --- |
| Material | Suporte literal não certifica o papel semântico do fator | Publicações incluem substituição de válvula e sugestão preventiva como fatores; outras listam danos resultantes como antecedentes | Manter validação semântica separada da validação literal |
| Material | Atribuição/contradições podem se perder mesmo com cópia | Uma análise privilegia uma alegada falta de peças, omitindo a informação posterior de que a peça estava disponível | Julgar a narrativa inteira, não só a citação recuperada |
| Material | Abstinência excessiva pode decorrer de critério incorreto | Razões exigem nome explícito da categoria, causa física ou falha efetiva apesar de um problema relatado concreto | Distinguir incerteza causal da capacidade de classificar o relato |
| Ressalva | Algumas abstenções são defensáveis | Falhas de citação/offset impedem publicação; outro relato não descreve qualquer evento concreto | Não tratar toda abstenção como erro semântico |
| Ressalva | Recuperação tem utilidade desigual | Há analogias estreitas de válvula, oxigênio, cintos ou configuração; outras são apenas contexto operacional amplo | Relevância é julgamento graduado, não confirmação da análise atual |
| Limite | Referência de IA não é referência humana | Não há especialista humano nem medida da precisão deste revisor | Concordância posterior será IA–IA, sem calibração humana inferida |

É defensável usar o processo para aprender a construir avaliação rastreável e
identificar esses modos de erro. Não é defensável declarar que o motor ou o juiz
foi validado por um profissional aeronáutico. A exigência de 100% de precisão não
é necessária para o exercício; reconhecer a origem e a incerteza das notas é.

## Artefatos e lacunas

Diretório local `apps/ai-worker/.runtime/phase3-local-v1/ai-specialist-v1/`:

- `adjustment-ai-ratings.json` e `confirmation-ai-ratings.json`: 72 e 144 registros,
  respectivamente, com identidade versionada de IA.
- Arquivos `*-justifications.json` e `judgments.jsonl`: justificativas específicas
  para cada dimensão, com escopo de leitura declarado.
- `summary-private.json`, `validation.json` e `manifest.json`: agregados e hashes.

Narrativas e justificativas individuais permanecem no diretório ignorado.
Não foram produzidas referências de fatores/conceitos nem anotações dos 1.080
pares do pool de relevância; F1 de fatores e Recall@K continuam não avaliados.
Não há medida de confiabilidade entre repetições, revisão humana ou estimativa
da precisão das notas desta IA. Uma única avaliação54, com amostra enriquecida,
não demonstra generalização. O subagente não modificou o worker congelado,
experimentos históricos ou critérios para obter aprovação.
