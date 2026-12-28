# Rubrica de avaliação — hazard-review.v1

Os julgamentos são decisões externas à análise. Cada formulário identifica relato,
versão e hash da narrativa, execução, configuração e rubrica. A narrativa original
e a análise ficam disponíveis para inspeção local. Não modificar uma resposta do
motor para representar a opinião do revisor.

| Dimensão | O que verificar |
| --- | --- |
| `fidelity` | Preservação do sentido, autoria, atribuição e ressalvas do relator |
| `support` | Sustentação semântica das afirmações na narrativa atual; ação corretiva não é automaticamente fator contribuinte |
| `relevance` | Utilidade dos casos recuperados como analogias, sem usá-los como evidência do caso atual |
| `uncertainty` | Se a conclusão ou abstenção corresponde à informação disponível, sem confundir causa desconhecida com impossibilidade de classificar |

Escala: `0` para erro material/falta de sustentação; `1` para sustentação parcial
ou omissão material; `2` para sustentação sem problema material identificado;
`not_assessable` quando faltar material. Esse último valor não é aprovação nem
nota intermediária. Sem publicação, fidelidade e sustentação das afirmações
publicadas não são avaliáveis; ainda é possível avaliar a justificativa da
abstenção. Sem as narrativas dos vizinhos, relevância não é avaliável.

O formulário usa a rubrica inglesa equivalente armazenada no código para que
dimensões e escala possam ser conferidas mecanicamente. Uma alteração de conteúdo
exige nova versão. A ausência de rótulo histórico explícito na narrativa não basta
para justificar abstenção. Correspondência literal não demonstra suporte semântico.

## Registros de julgamento

O avaliador recebe os formulários e duas listas separadas: humanos e juiz. Cada
registro tem exatamente os seguintes campos:

```json
{
  "review_id": "hash obtido do formulário",
  "dimension": "support",
  "rating": 1,
  "rater_version": "identificador do revisor ou configuração versionada do juiz"
}
```

A identificação da dimensão e do formulário impede comparar decisões de relatos,
execuções ou rubricas diferentes. A lista humana deve representar um revisor ou
uma adjudicação explicitamente identificada; para múltiplos revisores, calcule
concordância em pares separados antes de adjudicar. O juiz deve identificar modelo,
prompt e parâmetros por uma versão rastreável. Não misture configurações em uma lista.

O relatório informa matrizes 3 × 3, concordância exata e kappa não ponderado por
dimensão; não agrega dimensões conceitualmente distintas. Casos não avaliáveis e
ausentes são contados separadamente. A cobertura usa todas as dimensões de todos
os formulários. Kappa é indisponível quando não há pares numéricos ou a distribuição
degenerada torna o denominador zero.

O código não estabelece um limiar de calibração. A escolha da amostra, revisão
especializada, limiares, análise de discordâncias e confirmação independente são
necessárias antes de usar o juiz para comparar versões. Não otimizar o juiz no
teste final reservado. As tarefas geradas por `judge-template` não contêm rótulos
históricos; resultados e narrativas são tratados como dados não confiáveis.

## Anotações de fatores e relevância

`factor-score` recebe dois objetos `report_id -> [rótulos únicos]`. São identificadores
de fatores definidos por anotação externa, não textos livres a serem comparados
semanticamente. A ausência de predição em um relato anotado conta como conjunto
vazio. Sem rótulos de referência, a avaliação fica `not_assessed`.

`retrieval-score` recebe `report_id -> [IDs recuperados em ordem]` e
`report_id -> [IDs relevantes]`; `--exclusions` pode fornecer IDs do mesmo grupo ou
duplicatas. O próprio ID é sempre proibido. O conjunto de relevância deve ser
definido independentemente das respostas do recuperador; sua completude e validade
especializada não são garantidas pelo cálculo. Consultas anotadas com relevantes
e sem ranking recebem recall zero. Consultas sem qualquer relevante têm recall
indefinido e aparecem separadamente. É possível calcular recall macro e micro
sobre o universo explicitamente julgado; não alegar cobertura do corpus completo.
