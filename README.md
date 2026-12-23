# A skill `worstcase-reel` do Claude

Uma skill do Claude, chamada `worstcase-reel`, cria aquele tipo de vídeo viral no estilo "como sobreviver ao pior cenário": um narrador calmo, personagens em estilo desenho animado 2D, uma interface (HUD) escura (ex: "21:41 · 00:12 NA ÁGUA"), cartões com regras numeradas, pílulas, um quadro mostrando "os cálculos", legendas grandes que aparecem palavra por palavra e um gancho (cliffhanger) — "Só havia um problema" — que leva à PARTE 2. Você fornece ao Claude um cenário de "pior caso" (e o nome do seu aplicativo, caso queira que ele apareça no cartão final). O Claude escreve a história, desenha cada personagem e cenário usando código SVG, faz a animação, gera as legendas palavra por palavra e cria a trilha sonora e os efeitos sonoros — tudo via código. Formato: 1080x1920, 30 fps, com cerca de 95 segundos de duração.

100% criado com o Claude. Custo de US$ 0 por vídeo: não utiliza modelos de IA para geração de imagens ou vídeos, sem necessidade de créditos. A única coisa que você precisa fornecer é a voz: use sua própria chave da ElevenLabs (cerca de 1.400 caracteres por vídeo) ou a voz padrão gratuita do macOS.

## Instalação (Claude Code)
1. Descompacte o arquivo.
2. Mova a pasta para `~/.claude/skills/`:
```bash
mv worstcase-reel ~/.claude/skills/
```
3. Requer Python 3 com as bibliotecas `numpy`, `Pillow` e `cairosvg` (`pip install numpy pillow cairosvg`, além de `brew install cairo`), bem como o `ffmpeg` (`brew install ffmpeg`).
4. Para o narrador: configure `ELEVENLABS_API_KEY=...` nas suas variáveis ​​de ambiente ou em um arquivo `.env`, ou utilize a voz gratuita do macOS.

## Como usar
Abra o Claude Code em uma pasta vazia e diga:
"Use a skill `worstcase-reel`: o que fazer se o seu carro cair em um lago. Parte 1."

## Custo
US$ 0 para produzir o vídeo. A voz utiliza seus próprios créditos do ElevenLabs (aprox. 1.400 caracteres) ou a voz padrão do Mac (gratuita).
Em um Mac com chip M4, um vídeo de 97 segundos é renderizado em cerca de 75 segundos. A verificação de 4 quadros leva aproximadamente um segundo.

## Exemplo
`examples/car-into-water`: "Se o seu carro cair na água, não ligue para o 911." Rachel e seu filho Ben, um canal em
Tampa, 3 regras, os cálculos e um jacaré (para a parte 2). A voz já está incluída, portanto, a renderização não exige uma chave de API.

Fontes: Montserrat e JetBrains Mono, sob a licença SIL Open Font License (consulte `assets/fonts`).