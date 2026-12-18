# Colagem vertical local

A partir da raiz, com Python 3, NumPy, FFmpeg, NVENC e PANDORA Gratuito 1.0.9 já instalado:

```powershell
python <skills>/pandora-direction/collage-kit/spec2colagem.py runs/<canal>/<semana>/blocks/<id>.json --plano
python <skills>/pandora-direction/collage-kit/spec2colagem.py runs/<canal>/<semana>/blocks/<id>.json --jobs 2 --velocidade 1.15 --render
```

Sem `--render`, prepara a página, áudio, prévias e QA em Chromium, sem codificar o vídeo. A opção `--pandora` troca a raiz da instalação. Um bloco por vez, com prioridade abaixo da normal no Windows. O limite de dois trabalhos não cria duas renderizações. O programa não importa os clientes de voz, não solicita credenciais e não publica. A ausência de áudio correspondente interrompe o processo.

## Direção adaptativa

`--plano` lê só o roteiro, a direção existente e os recursos locais. Mostra uma linha por fala e não grava arquivos. A opção padrão escolhe a composição pelo tipo de cena e pelo texto. Uma fala mantém o mesmo tratamento até o próximo corte narrativo. Abertura, prova, convite e fecho preservam a identidade do canal. Fotos de prova ficam inteiras, sem anotações.

| Estilo | Pacote local | Uso |
|---|---|---|
| colagem | mg15.06-collage | Papel, letras e tiras |
| arquivo | lemo.archive-lighttable | Papel envelhecido, moldura de negativo e placa de data |
| mapa | lemo.satellite-briefing | Enquadramento e marcas de localização sobre foto ou mapa da spec |
| explicacao | herk.vox-explainer | Traços e setas animados |
| traco | mg15.02-line-art | Curvas de movimento e cortes em camadas |
| dados | code2mp4.tech | Tipografia técnica em painéis e comparações locais |
| orbital | code2mp4.orbital | Céu em paralaxe e trajetórias para astronomia |

São adaptações para Canvas vertical. O conversor carrega somente os auxiliares ou fontes usados, com origem e licença no plano. O pacote base é obrigatório. Se um pacote opcional estiver ausente, o plano registra o retorno à colagem. Para trocar uma escolha manualmente, acrescente por exemplo `"estilos": {"4": "explicacao", "8": "arquivo"}` à direção. A contagem começa em 1 e ignora falas exclusivas do longo. Use `--classico` para comparar com a colagem simples.

O multiplicador opcional `--velocidade 1.15` acelera a mixagem já existente e reposiciona as deixas. O padrão é 1. O limite de 2 s para a primeira frase continua ativo. Confira a escuta e a montagem antes de aprovar.

## Entrada por episódio

Para preparar a folha de 16 quadros de uma revisão em pasta separada, use a direção de `v2/direcao.json` e rode sem `--render`.

```powershell
python <skills>/pandora-direction/collage-kit/spec2colagem.py runs/<canal>/<semana>/blocks/<id>.json --versao v2 --velocidade 1.15 --jobs 2
```

`previa-16.jpg` amostra a composição HTML antes da codificação. A opção `cta_por_ultimo` preserva a conclusão e o convite como um trecho contínuo do áudio original. `fotos_cta` aceita até três fotos da própria montagem para pergunta, comentário e like. Sem seleção, o kit busca fotos do mesmo grupo no acervo do bloco e aplica movimento. `textos` permite substituir textos de cartões sem mexer nas falas.

O conversor cria `runs/estudio-local/<id>-colagem/direcao.json` na primeira execução. A seleção usa apenas o roteiro, o catálogo local de ilustrações e os créditos do pacote. O arquivo existente sempre prevalece, inclusive se a spec mudar. Para revisar só a direção antes de carregar o áudio, use

```powershell
python <skills>/pandora-direction/collage-kit/spec2colagem.py runs/<canal>/<semana>/blocks/<id>.json --so-direcao
```

Esse modo não chama modelos, Chromium, FFmpeg nem serviços de voz. A direção é um rascunho. A frase de abertura de até 2 s continua sendo verificada na montagem com o áudio. A direção do piloto continua sendo o exemplo manual de 17 linhas.

- `gancho` contém 3 a 5 palavras. As duas primeiras formam um título com até 20 caracteres e as demais vão na faixa de até 36.
- `objeto` seleciona o elemento animado. A biblioteca própria contém house, church, wind_face, dashing_away, face_with_rolling_eyes, speech_balloon e thumbs_up. Outros nomes precisam existir no acervo local de Fluent Emoji.
- `recorte` identifica uma foto do acervo para a moldura recortada. Nunca aplicar essa moldura à prova.
- `abertura` opcional usa `fala` (a partir de 1) e `fim_s` para antecipar a primeira frase de outra fala em cache. O corte deve cair em uma pausa verificada. `cartela_final` mantém uma chamada visual única durante o fecho.
- `rotulos` acrescenta textos de apoio por número de fala, contando de 1. As deixas de palavra do bloco mantêm prioridade. `pergunta` resume o convite e `fecho` corresponde às últimas palavras da gravação.
- `credito_prova` complementa a atribuição original com URL e licença. A imagem proof é ajustada inteira e a fonte aparece fora da imagem. Conferir os créditos antes de qualquer uso.

## Funcionamento e limites

O cache deste projeto guarda WAVs por fala e uma mixagem. A chave vem da voz e da fala, incluindo a variante da pergunta unida ao CTA. A correlação com a mixagem confirma cada trecho. As palavras são estimadas pelo mesmo peso do renderizador original (comprimento + 2). A montagem troca os dois últimos trechos inteiros e usa fades curtos nas folgas. Música e efeitos já mixados também mudam de posição. Conferir de ouvido. O CTA deste kit pressupõe a configuração de Shorts do Fato e uma frase de fecho separada.

A página usa composições verticais próprias de Guarapari e o código local de mg15.06-collage, de PANDORA / Suavi, baseado em Vincentwei1021/mg-styles-15, demo 06 (MIT, copyright 2026 Vincentwei1021). O conversor copia sete cenas de referência e o catálogo para a pasta de trabalho. Incorpora o motor de colagem local para letras recortadas, texturas e tiras. Os elementos marinhos de demonstração ficam de fora. O formato de lista usa 3 a 4 itens separados por •. Pares nome:valor e trios ou quartetos data:evento acionam comparação e linha do tempo. Campos fora dos limites usam faixa própria. Os mapas destacam o estado. Quando a parada inclui município, a malha local mostra o município inteiro em destaque. Os clips são quadros de arquivo animados, sem reprodução contínua do vídeo de origem.

O QA mede a área pintada por grupo a 1/8 da resolução em cada quadro. Recortes intencionais dentro da mesma colagem não são tratados como colisões. Também verifica a abertura, o movimento de quadro 0 para 1, o início da fala no WAV e o tempo estimado da primeira frase. O whoosh entra no tempo zero. Promessa narrativa, interpretação, identidade factual das fotos e continuidade de voz exigem revisão humana.

## Saídas locais

As saídas ficam em `adaptativa/` ou `classica/`, com subpasta `115x/` se acelerado. A direção compartilhada e o piloto original permanecem na pasta pai. A prévia produz `plano-visual.json`, `estilos.jpg` com tempos e estilos, `index.html`, `job.json`, `timeline.json`, `creditos.md`, `qa.json`, `inicio.jpg` e `prova.jpg` quando houver. O render também gera o MP4 e `contato.jpg` com 16 quadros do vídeo. Rodar de novo na mesma variante substitui os derivados. Preserve uma versão aprovada antes de regenerar. Não versionar os recursos copiados, o cache nem as mídias geradas.
