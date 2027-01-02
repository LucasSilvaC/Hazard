# Elementos 3D

| Elemento | Técnica | Onde aparece | Componente |
| --- | --- | --- | --- |
| Aeronave | three.js | Visão geral | `hz-aircraft-plate` |
| Gravador de voo | CSS | Lista de incidentes vazia e fila sem seleção | `hz-flight-recorder` |
| Horizonte artificial | CSS | Operações de IA sem atividade | `hz-artificial-horizon` |

## Aeronave

É um bimotor comercial genérico, construído por código, sem arquivo de modelo externo. O traço escuro e a projeção ortográfica seguem o desenho técnico. O usuário escolhe entre perspectiva, planta, perfil e frente, ou arrasta para girar.

- A legenda informa que o modelo é ilustrativo. Não marque peças da aeronave como causa ou local de um evento: os relatos não fornecem essa localização.
- A cena só é desenhada quando algo muda; parada, não consome processamento.
- O three.js fica em um arquivo separado, de cerca de 115 kB comprimidos, baixado apenas quando a prancha aparece.
- Sem WebGL, aparece uma silhueta estática.
- As cores vêm de `tokens.css`.

## Instrumentos em CSS

As peças usam `perspective`, `transform-style: preserve-3d` e faces posicionadas, sem imagens nem JavaScript. Elas são decorativas e ficam ocultas para leitores de tela; o texto ao lado transmite a informação.

O gravador usa tijolo porque os gravadores reais são pintados de laranja. Ele representa o registro preservado. O horizonte aceita `--roll` (inclinação) e `--pitch` (deslocamento vertical).

```html
<hz-empty-state illustration="recorder" title="..." description="..." />
<hz-empty-state illustration="horizon" title="..." description="..." />
```

## Limites

- Use no máximo um elemento 3D por tela.
- Não coloque elementos 3D em telas de leitura ou decisão, como o detalhe do incidente e a revisão em andamento.
- Não adicione rotação contínua, brilho ou partículas.
