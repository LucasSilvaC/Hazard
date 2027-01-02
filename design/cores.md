# Cores

Todas as escalas têm saturação baixa. Os nomes técnicos são os do Tailwind, para que classes como `bg-slate-100` usem a paleta do Hazard sem adaptação. Os valores completos estão em [tokens.css](../apps/web/src/styles/tokens.css) e no [exemplo](exemplo/index.html#cores).

## Papéis

| Nome | Escala | Cor principal | Uso |
| --- | --- | --- | --- |
| Aço | `slate` | `#566169` | Texto, bordas e fundos |
| Azul institucional | `brand` | `#2f4f6b` | Botão principal, seleção, links e registro humano |
| Ocre | `amber` | `#957a33` | Revisão necessária, evidência textual e foco do teclado |
| Musgo | `emerald` | `#4a6a4c` | Concluído e aprovado |
| Petróleo | `sky` | `#41666f` | Informação, job na fila e categoria corrigida |
| Tijolo | `rose` | `#86453a` | Falha e rejeição |
| Cabeçalho | `cockpit` | `#14212d` | Somente a barra superior |

## Neutros

| Token | Valor | Uso |
| --- | --- | --- |
| `slate-50` | `#f2f4f5` | Fundo da página |
| branco | `#ffffff` | Painéis, tabelas e campos |
| `slate-200` | `#cfd5d9` | Borda de painel e divisória |
| `slate-300` | `#89949b` | Borda de campo e de botão |
| `slate-400` | `#68737a` | Texto de exemplo em campos |
| `slate-600` | `#46515a` | Texto de apoio |
| `slate-950` | `#121b23` | Títulos e números |

A borda de campo é mais escura que a de painel para que o controle seja identificável. Não troque uma pela outra.

## Como aplicar estado

Use fundo `50`, borda `300` e texto `800` ou `900` da mesma escala. Todo estado leva um rótulo escrito; a cor sozinha não basta.

## Contraste

| Combinação | Razão | Mínimo |
| --- | --- | --- |
| `slate-600` sobre `slate-50` | 7,36 | 4,5 |
| `slate-500` sobre `slate-50` | 5,75 | 4,5 |
| `slate-400` sobre branco | 4,86 | 4,5 |
| Branco sobre `brand-600` | 8,57 | 4,5 |
| `amber-900` sobre `amber-50` | 10,59 | 4,5 |
| `emerald-800` sobre `emerald-50` | 9,22 | 4,5 |
| `sky-800` sobre `sky-50` | 9,26 | 4,5 |
| `rose-800` sobre `rose-50` | 10,08 | 4,5 |
| Borda `slate-300` sobre branco | 3,10 | 3 |
| Foco `amber-500` sobre `slate-50` | 3,73 | 3 |
| Foco `amber-500` sobre `cockpit-950` | 3,98 | 3 |

O comando `design:build` recalcula esses pares e outros usados na interface.

## Gráficos

| Série | Cor | Traço |
| --- | --- | --- |
| Concluídas | `#5d7d5d` | Contínuo, círculo |
| Revisão necessária | `#957a33` | Tracejado, triângulo |
| Revisões humanas | `#2f4f6b` | Contínuo, quadrado |
| Jobs criados | `#68737a` | Pontilhado, círculo vazado |

Os símbolos aparecem na legenda e, em séries de até 14 dias, também nos pontos. As linhas ligam os valores sem suavização, porque uma curva sugeriria medições que não existem.

## Marca

O app usa [hazard-icon-institucional.svg](../apps/web/public/assets/hazard-icon-institucional.svg), versão do ícone na paleta atual, para fundo escuro. Os arquivos em [assets/](../assets/) conservam as cores originais, em roxo e amarelo.
