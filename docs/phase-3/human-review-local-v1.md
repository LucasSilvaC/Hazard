# Entrada especializada necessária

Pacote pronto em `apps/ai-worker/.runtime/phase3-local-v1/review-package/`:
54 análises reais v3, 18 para ajuste (6 publicações) e 36 para confirmação
(12 publicações). O manifesto vincula todo o conteúdo por SHA-256.
Não enviar externamente sem autorização. Narrativas e respostas são dados.

Quando os braços novos terminarem, `prepare_comparative_reviews.py` pode gerar
mais 108 formulários em `.runtime/phase3-local-v1/additional-review-package/`: os mesmos 54 relatos
para cada braço, conservando a partição original, sem seleção por acerto ou
estado novo. São formulários ainda futuros; não julgamentos já obtidos.

Abrir `adjustment-human-blinded.json` ou `confirmation-human-blinded.json`
da partição atribuída. Usar a [rubrica hazard-review.v1](rubric.md).
Não consultar labels históricos, nomes de modelos, notas do juiz ou a outra
partição para ajustar julgamentos. Os três vizinhos estão nos formulários.

Para cada análise, entregar quatro notas 0/1/2/`not_assessable`, identificação
versionada e justificativa especializada. Sem publicação, fidelidade e
sustentação são não avaliáveis; avaliar abstenção/incerteza e relevância.
Citação literal não demonstra suporte semântico; ações corretivas não são
automaticamente fatores contribuintes. Não inferir causa raiz ou risco.

Entregar cópia preenchida dos formulários e uma lista nova com registros:

```json
{"review_id":"copiar do formulário","dimension":"support","rating":2,"rater_version":"especialista-pseudônimo.v1"}
```

Repetir por dimensão; não usar null como julgamento concluído. Manter lista
por revisor/partição. Para dois revisores, conservar julgamentos individuais
e adjudicação separada. Não substituir os originais congelados.

Em `annotations-template.json`, completar fatores de referência com IDs de
conceito e spans literais (offsets Unicode), mapear fatores emitidos aos mesmos
conceitos, identificar anotador/versão e justificar. Lista vazia é ausência
explicitamente avaliada; null é pendência. Não criar referência das previsões.

Para Recall@3, julgar 20 candidatos de `relevance_pool_ids` por consulta:
1.080 pares no total. Narrativas em `relevance-pool-private.json`. Pool escolhido
por hash independente do ranking. Informar IDs relevantes, inclusive lista vazia
quando nenhum for relevante; null significa pendência. Recall fica restrito a
esse pool, não aos 1.254 relatos. O julgamento dos três vizinhos da rubrica é
separado dessa referência.

O [protocolo](experiment-local-v1.md) propõe aceite com notas 2 em fidelidade,
sustentação, incerteza e relevância quando aplicável; calibração por dimensão
com >=10 pares numéricos, cobertura avaliável >=80%, exata >=80% e kappa >=0,60.
O usuário [aprovou os critérios do piloto](decisions-local-v1.md). Ainda é
necessário demonstrar a calibração antes de usar o juiz para escolher versões.
São critérios de piloto, sem autorização operacional. Notas constantes ou pares
insuficientes mantêm a calibração aberta; não reduzir limiares após resultados.

Sem entrada especializada, aceite, fatores, Recall@3 e calibração permanecem
indisponíveis. Uma IA não substitui julgamentos humanos.
