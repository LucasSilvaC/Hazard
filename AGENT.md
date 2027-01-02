# Instruções do projeto Hazard

## Contexto do produto

O analista de segurança operacional trabalha com narrativas que podem ser incompletas ou ambíguas. O Hazard organiza o conteúdo declarado nos relatos e permite inspecionar como cada análise chegou a uma classificação ou foi encaminhada para revisão.

O [recorte inicial proposto](docs/adr/adr-0004-corpus-asrs-e-avaliacao.md) usa o Aviation Safety Reporting System (ASRS) como base histórica e concentra a primeira amostra em manutenção ou comunicação operacional. O recorte definitivo depende da cobertura dos rótulos e da disponibilidade de avaliação humana.

## Vocabulário

| Termo | Definição no projeto |
| --- | --- |
| Relato | Narrativa da fonte, identificada de forma estável e preservada para consulta |
| Incidente | Registro operacional acompanhado no Hazard, associado ao relato de origem |
| Categoria | Classe da taxonomia usada para descrever o tipo de incidente |
| Fator contribuinte relatado | Circunstância mencionada na narrativa, vinculada a um trecho que sustenta a afirmação |
| Evidência textual | Trecho verificável na versão de referência da narrativa |
| Análise | Resultado versionado que reúne classificação, fatores, evidências e casos semelhantes |
| Caso semelhante | Incidente recuperado por similaridade entre narrativas |
| Job de análise | Unidade assíncrona de trabalho para produzir uma análise |
| Revisão humana | Decisão sobre uma análise específica, com resultado, justificativa e identificação do revisor |
| Conjunto de referência | Amostra versionada com rótulos ou julgamentos usados para avaliar o sistema |

O resultado do motor é separado da decisão de revisão. A interface deve mostrar a origem de cada informação, inclusive quando a evidência for insuficiente. A validação de uma análise descreve a avaliação do resultado dentro do Hazard.

## Estrutura e estágio

- `apps/web/` abriga a interface Angular. `apps/api/` concentra as regras de negócio e o ciclo de vida dos jobs em Go. `apps/ai-worker/` reúne a inferência em Python e LangGraph.
- `contracts/` reúne os contratos REST e dos jobs. `evaluation/` reúne os conjuntos de referência, avaliadores e experimentos. `infra/` concentra o ambiente local e as migrações.
- `design/` documenta o padrão visual da interface e traz um exemplo em HTML. Consulte o [guia](design/README.md) antes de alterar telas.
- `assets/` guarda o logotipo e o ícone em SVG e PNG para uso compartilhado.
- O monorepo tem documentação, preparação ASRS e avaliação Python em `evaluation/`. O [protocolo da fase 1](docs/phase-1/plan.md) define o primeiro baseline de problema principal no recorte de manutenção. Esse alvo experimental não substitui a definição de categoria do produto.
- As aplicações têm diretórios iniciais; seus comandos serão definidos conforme forem implementadas. Preparação e testes de dados estão documentados em [docs/dataset/](docs/dataset/README.md).

## Como trabalhar no projeto

- Consulte a [arquitetura](docs/architecture/README.md) e o [roadmap](docs/roadmap.md) antes de alterar responsabilidades entre os componentes.
- Consulte o [índice de ADRs](docs/adr/README.md) ao propor uma decisão arquitetural. Registre decisões novas como `Proposed` até que sejam aceitas explicitamente.
- Preserve a rastreabilidade entre relato, evidência, versão da análise e revisão humana. Mantenha os contratos entre a API e o worker versionados.
