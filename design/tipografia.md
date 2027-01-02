# Tipografia

| Família | Papel | Classe |
| --- | --- | --- |
| Public Sans | Interface: títulos, rótulos, botões, tabelas e números | `font-sans` (padrão) |
| Source Serif 4 | Texto escrito pela fonte: narrativa e trechos de evidência | `font-serif` |
| Roboto Mono | Identificadores copiáveis: `report_id`, hash, versões e códigos | `font-mono` |

A Public Sans foi criada para os sites do governo dos Estados Unidos, o que explica o tom administrativo. As três famílias são livres (SIL Open Font License) e vão junto com o app; nenhuma requisição externa é feita.

## Serifa indica a fonte

A narrativa e as citações aparecem em Source Serif 4 em todas as telas. Classificações, fatores, justificativas e avisos ficam em Public Sans. Assim o analista distingue o que o relato diz do que o motor ou o revisor concluiu. Não use serifa como enfeite em títulos.

## Escala

| Uso | Tamanho | Peso | Classe |
| --- | --- | --- | --- |
| Número de indicador | 30 px | 600 | `text-3xl font-semibold tabular-nums` |
| Título da página | 36 px (30 px no celular), espaçamento de -0,02 em | 600 | `text-3xl sm:text-4xl font-semibold` |
| Descrição da página | 16 px | 400 | `text-base` |
| Navegação | 15 px | 500 | `text-[0.9375rem] font-medium` |
| Título de painel | 14 a 16 px | 600 ou 700 | `text-base font-semibold` |
| Narrativa | 16 px, entrelinha de 28 px | 400 | `font-serif text-base leading-7` |
| Texto corrente e tabela | 14 px | 400 | `text-sm` |
| Rótulo e apoio | 12 px | 400 a 600 | `text-xs` |

## Regras

- Escreva rótulos com inicial maiúscula e o resto em minúsculas. Não use caixa alta com letras espaçadas.
- Use `tabular-nums` em números e datas que se alinham em coluna.
- Não use texto menor que 12 px.
- Não use monoespaçada para textos comuns; ela marca valores técnicos.
