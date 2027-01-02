# Padrão visual do Hazard

O Hazard se apresenta como um sistema de registro técnico: a referência são relatórios de investigação e desenhos de engenharia aeronáutica. A interface deve parecer sóbria, legível e auditável.

Abra [exemplo/index.html](exemplo/index.html) direto no navegador para ver o padrão aplicado. A página funciona sem servidor e sem internet.

| Documento | Conteúdo |
| --- | --- |
| [cores.md](cores.md) | Paleta, papel de cada escala, contraste e gráficos |
| [tipografia.md](tipografia.md) | Famílias, tamanhos e quando usar cada uma |
| [componentes.md](componentes.md) | Estrutura da página, painéis, selos, formulários e estados |
| [elementos-3d.md](elementos-3d.md) | Aeronave em three.js e instrumentos em CSS |

## Princípios

1. **A cor informa.** Aço e branco ocupam quase toda a tela. Azul indica ação ou seleção; ocre, musgo, petróleo e tijolo indicam estado.
2. **A tipografia mostra a origem.** Texto em serifa foi escrito pela fonte do relato. Texto sem serifa pertence ao sistema.
3. **Bordas separam, sombras não.** Painéis têm cantos quase retos e borda de 1 px.
4. **Movimento responde a uma ação.** Nada gira ou pulsa como decoração.
5. **O sistema não finge ser um órgão público.** Não use brasões, selos oficiais, bandeiras ou nomes de agências como se fossem do Hazard. O rodapé declara que o projeto é independente.

## Onde alterar

O código do app é a fonte. A pasta `exemplo/gerado/` contém cópias e não deve ser editada.

| Para mudar | Edite |
| --- | --- |
| Cores, fontes e cantos | [tokens.css](../apps/web/src/styles/tokens.css) |
| Cores dos gráficos | [chart-theme.ts](../apps/web/src/app/shared/ui/echarts-panel/chart-theme.ts) |
| Gravador de voo e horizonte | [elementos-3d.css](../apps/web/src/styles/elementos-3d.css) |
| Aeronave | [aircraft-scene.ts](../apps/web/src/app/shared/ui/aircraft-plate/aircraft-scene.ts) |

Depois de alterar, rode na raiz do repositório:

```powershell
npm --prefix apps/web run design:build
```

O comando atualiza o exemplo e falha se um par de cores documentado perder o contraste mínimo ou se um gráfico usar uma cor fora da paleta.
