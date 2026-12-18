# Dossiê de provas: trabalho humano de criação e edição

Para usar se o YouTube marcar um vídeo como conteúdo reutilizado, repetitivo, "inautêntico" ou "produzido em massa", ou travar a monetização. Cada vídeo tem uma pasta `AAAA-MM-DD_canal_slug/` com a linha do tempo, quem fez o quê, as horas e iterações estimadas, o roteiro e suas reescritas, a checagem de fatos com fontes, a direção e a montagem, os créditos e licenças, a voz, os renders (só hash) e o pacote de publicação.

Como foi montado: tudo vem de arquivos que já existiam no repositório, por script (`collect.py`), sem gerar mídia e sem gastar nada. MP4 e áudio entram só por hash (sha256) e tamanho; texto e imagens pequenas são copiados, porque quase todo o material de montagem fica fora do git. E-mails de conta, IDs de canal/projeto, chaves e caminho do usuário são omitidos nas cópias. As horas são um piso, estimado por commits e datas de arquivo, e não incluem o tempo de revisão do o dono do canal fora do repositório.

{{INDICE}}

## Rotina de atualização

1. Quando um vídeo novo for agendado (ou publicado), acrescentar uma entrada em `dossier/videos.json` (copiar a de um vídeo do mesmo grupo e ajustar `slug`, `bloco`, `video_id`, `data`, `titulo`, `trabalho`).
2. Rodar `python collect.py <trecho-do-nome-da-pasta>` e depois `python collect.py --so-indice` (o primeiro já refaz este índice).
3. `python collect.py --descobrir` lista IDs que aparecem nos registros de upload (e no dashboard local) e ainda não estão no manifesto.
4. Commit só de `runs/_provas/` e `dossier/`.

## Como usar numa contestação

Passos conforme a página oficial "Monetization is disabled for my channel" (https://support.google.com/youtube/answer/1727191), lida em 2026-12-16: o recurso (apelação) pode ser feito em até 21 dias, ou o canal pode se candidatar de novo 90 dias depois da suspensão; a resposta da equipe vem em até 14 dias. O ponto de partida é a seção "Ganhos" (Earn) do YouTube Studio, que mostra qual política foi apontada. Releia essa página antes de enviar: prazos e botões mudam.

1. Descubra qual política foi apontada e quais vídeos (Studio > Ganhos).
2. Para cada vídeo citado, abra a pasta dele aqui e use o `README.md` (linha do tempo e iterações) e o `INDICE.md` (arquivos com hash).
3. Anexe só o necessário: README do vídeo, `roteiro-historico.md`, `checagem-fatos.md`, `pacote-publicacao.md` e as imagens de conferência. Antes de enviar, confira se nada interno vazou (e-mails, IDs privados, nomes internos de conta).
4. Use o texto abaixo, trocando os campos `[...]`.

## Base: o que a política pública diz

Fontes (lidas em 2026-12-16; as citações são trechos curtos, a redação das páginas pode mudar):

- Políticas de monetização de canais do YouTube, EN: https://support.google.com/youtube/answer/1311392?hl=en · PT-BR: https://support.google.com/youtube/answer/1311392?hl=pt-BR
- Atualização de julho de 2025 (registro de mudanças de política): https://support.google.com/youtube/answer/10008196?hl=en
- Monetização desativada / recurso / nova candidatura: https://support.google.com/youtube/answer/1727191?hl=en

Trechos usados:

- Definição do que é problema: "Generic or repetitive content includes content that looks like it’s made with a template" (PT-BR: "Conteúdo genérico ou repetitivo é aquele que parece ter sido criado com um modelo pronto").
- O critério: "the substance of each video should be materially varied and deliver creative, educational, or other value" (PT-BR: "seja significativamente variado e ofereça valor criativo, educativo ou de outro tipo").
- Exemplo permitido: "Same intro and outro for your videos, but the bulk of your content is different". Ou seja, moldura repetida pode, conteúdo repetido não.
- O que a política mira: "Similar or repetitive content with low educational value, commentary, narratives, or minimal variation across videos", "Image slideshows, templated storylines, or scrolling text with minimal or no narrative, commentary, or educational value" e "AI-generated content made with generic or unoriginal templates giving the impression of mass production".
- Ferramentas automatizadas: "If you use automated tools or templates to help create your content" ... "the final product must still demonstrate your creative vision". A página dá como aceitável, por exemplo, "using AI to edit your video scripts or generate a unique background visual for your content".
- Renomeação: "We are also renaming this policy from “repetitious content” to “inauthentic content.”" (na página PT-BR consultada o nome aparece como "conteúdo não original"). O registro de mudanças diz: "On July 15, 2025, YouTube is updating our guidelines to better identify mass-produced and repetitious content."
- Conteúdo reutilizado (outra política, sobre reaproveitar vídeo de terceiros): vale a diferença visível para o original, "if viewers can tell that there’s a meaningful difference between the original video and your video".

## Modelo de texto: pt-BR

> **Assunto:** Pedido de nova análise: [canal], vídeo(s) [títulos/IDs] (conteúdo inautêntico / repetitivo)
>
> Olá, equipe do YouTube.
>
> Peço a revisão da decisão sobre [o vídeo / os vídeos / a monetização do canal] [nome do canal]. Entendo que a política de conteúdo genérico ou repetitivo (hoje "conteúdo inautêntico") se aplica a conteúdo que "parece ter sido criado com um modelo pronto" e pede que a substância de cada vídeo seja "significativamente variada" e ofereça "valor criativo, educativo ou de outro tipo". Os vídeos do canal atendem a isso pelos motivos abaixo.
>
> 1. **Cada vídeo tem roteiro próprio, escrito e revisado sob direção de uma pessoa.** Os roteiros passam por reescritas pedidas por mim após ver o resultado (ritmo, ganchos, voz, pausas, imagens que acompanham a fala). O histórico de versões e as diferenças entre elas estão em `roteiro-historico.md` de cada pasta.
> 2. **Cada fato é checado antes de ir ao ar**, com pelo menos duas fontes independentes e, quando existe, uma fonte primária. As fontes e o veredito de cada afirmação estão em `checagem-fatos.md`, e as fontes também ficam no comentário fixado e na descrição.
> 3. **A edição é feita vídeo a vídeo**: direção de cena e de quadros, recortes e animação de imagens, diagramas e cartões com os números, mixagem e conferência de sobreposição e área segura. Os arquivos de direção, os planos de quadros, o QA e as imagens de conferência (contact sheets) estão no `INDICE.md`.
> 4. **O material tem origem e licença registradas** (Wikimedia Commons, Pixabay e fontes públicas), com autor, licença e página em `material-licencas.md` e `pacote-publicacao.md`. Não usamos vídeos de terceiros sem licença nem reaproveitamos conteúdo de outros canais.
> 5. **A forma muda de um vídeo para outro.** A identidade visual e a sequência de abertura são uma moldura repetida, mas o assunto, os fatos, o roteiro, as imagens e a estrutura de cada vídeo são diferentes, como a política permite ("Same intro and outro for your videos, but the bulk of your content is different").
> 6. **Uso transparente de ferramentas.** A narração é sintética (clone da minha própria voz e voz da biblioteca do ElevenLabs) e todo upload leva o selo de conteúdo alterado ou sintético. Ferramentas de IA ajudam na pesquisa, no rascunho e na montagem, mas a decisão editorial, a revisão e a aprovação de cada vídeo são minhas; nada é publicado sem a minha aprovação.
> 7. **Esforço documentado.** Em [vídeo] foram [N] iterações (commits, versões renderizadas e regravações de voz) e cerca de [N] horas de trabalho registrado, como mostra o `README.md` da pasta do vídeo.
>
> Anexo o dossiê dos vídeos citados. Fico à disposição para qualquer informação adicional.
>
> [Nome]

## Template: English

> **Subject:** Request for review: [channel], video(s) [titles/IDs] (inauthentic / repetitive content)
>
> Hello YouTube Team,
>
> I am asking you to review the decision on [the video(s) / the monetization of] [channel name]. I understand the policy on generic or repetitive content (now "inauthentic content") covers content that "looks like it’s made with a template", and asks that "the substance of each video should be materially varied and deliver creative, educational, or other value". The videos on this channel meet that bar, for these reasons:
>
> 1. **Every video has its own script, written and revised under a person's direction.** The scripts go through rewrites I requested after reviewing each result (pacing, hooks, voice, pauses, visuals that match the narration). The version history and the differences between versions are in each folder's `roteiro-historico.md`.
> 2. **Every claim is fact-checked before publishing**, against at least two independent sources and, when one exists, a primary source. Sources and the verdict for each claim are in `checagem-fatos.md`; the sources are also in the pinned comment and the description.
> 3. **Each video is edited individually**: scene and frame direction, cut-outs and animation of images, diagrams and number cards, mixing, and automatic checks for overlap and safe area. Direction files, frame plans, QA reports and review contact sheets are listed in `INDICE.md`.
> 4. **Every asset has a recorded source and license** (Wikimedia Commons, Pixabay and public sources), with author, license and page in `material-licencas.md` and `pacote-publicacao.md`. We do not use third-party videos without a license, and we do not reuse other channels' content.
> 5. **The substance changes from video to video.** The visual identity and the opening are a repeated frame, but the topic, facts, script, images and structure of each video are different, which the policy allows ("Same intro and outro for your videos, but the bulk of your content is different").
> 6. **Transparent use of tools.** The narration is synthetic (a clone of my own voice and a stock voice from ElevenLabs) and every upload carries the altered/synthetic content disclosure. AI tools help with research, drafting and assembly, but the editorial decisions, review and approval of every video are mine ("the final product must still demonstrate your creative vision"); nothing is published without my approval.
> 7. **Documented effort.** [Video] took [N] iterations (commits, rendered versions and voice re-recordings) and roughly [N] hours of recorded work, as shown in the folder's `README.md`.
>
> I attach the dossier for the videos in question. Please let me know if you need anything else.
>
> [Name]

## Avisos

- Os campos entre colchetes e os números de horas/iterações devem vir do `README.md` da pasta de cada vídeo; não invente nem arredonde para cima.
- Só afirme o que o dossiê mostra. Se uma pasta tiver "Lacunas desta coleta", resolva antes de citar o item.
- Vídeos de outros canais e as pendências aparecem com a situação registrada nos arquivos do repositório; confira no Studio antes de usar.
