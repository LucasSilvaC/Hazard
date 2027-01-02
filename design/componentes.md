# Componentes

Os componentes compartilhados ficam em [shared/ui](../apps/web/src/app/shared/ui/).

## Estrutura da página

```text
┌ Hazard   Incidentes  [Fila]  Visão geral  IA ──┐  barra fixa, 64 px
│                                                │
│ Título da página                               │
│ Uma frase sobre a tarefa        [filtro] [⟳]   │
│                                                │
│ Conteúdo                                       │
├ Rodapé: aviso de demonstração e independência ─┤
└────────────────────────────────────────────────┘
```

O conteúdo tem largura máxima de 88 rem. Abaixo de 1024 px, a navegação abre pelo botão de menu, dentro da própria barra.

### Barra superior

- Marca e navegação dividem uma única linha sobre `cockpit-950`. Não empilhe faixas de aviso, marca e menu.
- A página atual fica em branco com uma linha de 3 px na base; as demais usam `brand-300`.
- Não repita na barra o que já está na página, como nome da seção, data ou descrição do produto.

### Cabeçalho da página

- O título repete o nome usado na navegação.
- A descrição é uma frase curta que diz o que fazer ou o que a tela mostra. Não use uma linha de seção acima do título nem régua abaixo dele; o espaço faz a separação.
- Filtro, seletor e botões têm 40 px de altura e ficam alinhados à base do título.

## Peças

| Peça | Regra |
| --- | --- |
| Cabeçalho da página (`hz-page-header`) | Título, uma frase e ações à direita |
| Filtro segmentado | Opções unidas por divisórias `slate-300`; a ativa usa `brand-600` |
| Atualizar (`hz-refresh-button`) | Só ícone, com nome acessível; gira durante o carregamento |
| Painel | Fundo branco, borda `slate-200`, canto de 2 px, sem sombra |
| Indicadores (`hz-metric-tile`) | Agrupe em uma grade com `gap-px border border-slate-200 bg-slate-200`; o quadrado colorido indica o tom |
| Selo (`hz-status-badge`) | Retângulo com borda, marcador quadrado e texto |
| Tabela | Cabeçalho em `slate-50`, linhas separadas por borda, sem zebra |
| Evidência | Fundo `amber-100`; o trecho ativo usa `amber-300` com contorno |
| Paginação (`hz-pagination`) | Intervalo e total à esquerda, páginas à direita; no celular, só anterior, próxima e "2 de 5" |
| Ler mais (`hz-read-more`) | Recolhe texto longo com esmaecimento; o que já cabe aparece inteiro, sem botão |
| Registro humano | Painel com borda superior de 4 px em `brand-600`, para separá-lo do resultado do motor |
| Estado vazio (`hz-empty-state`) | Explica o que falta e oferece a próxima ação; aceita `illustration` |

## Listas longas e leitura

- A linha inteira da lista abre o item: o link do título cobre a linha, e os outros controles ficam acima dele. No hover, a linha usa `brand-50`, o título é sublinhado e a seta avança.
- Todo item clicável tem `cursor-pointer` e uma mudança visível no hover. Controles desabilitados usam `not-allowed`.
- Na lista, o relato ocupa duas linhas (três no celular). "Ler mais" mostra o texto completo sem sair da página.
- Filtro, página e tamanho ficam na URL, para que voltar e compartilhar o link preservem o lugar na lista.
- A página de leitura tem uma barra fixa com volta à lista, posição e anterior/próximo. O texto da fonte tem no máximo 72 caracteres por linha.
- Clicar em uma citação abre o relato, se estiver recolhido, e rola até o trecho.

### Grifos numerados

- Cada item da análise com citação tem um número em `amber-800`, repetido no início do grifo correspondente (`hz-annotated-narrative`).
- Passar o cursor ou focar o item destaca o grifo; passar o cursor no grifo destaca o item. O clique fixa o destaque. Em trechos citados por mais de um item, cada clique no grifo passa ao próximo.
- Itens de análise inconclusiva aparecem sob o aviso "Apontamentos do motor, não publicados" e usam "Categoria considerada", nunca "Categoria proposta".

## Botões e campos

| Tipo | Aparência | Uso |
| --- | --- | --- |
| Principal | Fundo `brand-600`, texto branco | A ação que conclui a tarefa do bloco |
| Secundário | Fundo branco, borda `slate-300` | Limpar, abrir, voltar |
| Desabilitado | Opacidade reduzida ou fundo `slate-200` | Ação ainda indisponível |

Campos têm rótulo visível acima. O texto de exemplo mostra o formato e não substitui o rótulo.

## Foco e movimento

- O foco do teclado é um contorno de 3 px em `amber-500`, definido em [styles.css](../apps/web/src/styles.css) para todos os controles.
- O primeiro item focável é o link para pular ao conteúdo.
- Com redução de movimento ativa no sistema, carregamentos ficam estáticos e a aeronave troca de vista sem transição.
