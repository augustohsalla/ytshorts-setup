# YTShortsSetup

Um conjunto de **skills para agentes, regras e um motor de render de referência** para tocar canais faceless de YouTube Shorts (e vídeos longos) com agentes de IA. Nasceu de uma operação real com vários canais e foi generalizado para funcionar com **qualquer nicho, idioma ou estilo visual**.

> Você traz um nicho e um perfil de canal. As skills trazem pesquisa, roteiro, checagem de fatos, portões de originalidade, render determinístico, pacote de upload e ciclo de medição, com uma pessoa aprovando tudo o que vai ao ar.

- **22 skills em 10 plugins**: veja [`CATALOG.md`](CATALOG.md) (gerado a partir dos arquivos).
- **33 decisões documentadas** com o motivo e o parâmetro para mudar cada uma: [`knowledge/decision-log.md`](knowledge/decision-log.md) (em inglês).
- **Serve para qualquer agente:** Claude Code, Codex, Antigravity/Gemini, Cursor ou qualquer um que leia Markdown.
- **Grátis por padrão:** voz grátis (Edge TTS), licenças livres de filmagem, nenhum serviço pago obrigatório. O pago é opcional e contabilizado ([`docs/costs.md`](docs/costs.md)).
- **Portões de verdade:** um Short não renderiza sem registro de checagem de fatos, e editar uma frase depois invalida o registro.

## Como começar (cerca de 20 minutos, sem gastar)
```bash
git clone https://github.com/<voce>/ytshorts-setup && cd ytshorts-setup
python scripts/doctor.py
python scripts/init_workspace.py --dest ~/meus-canais --channel meu-canal --agent claude   # ou codex | gemini | cursor | generic
# edite ~/meus-canais/CONTEXT.md e peça ao agente: "Rode channel-profile para meu-canal"
```
Depois siga [`docs/getting-started.md`](docs/getting-started.md) (em inglês) para renderizar e passar pelo portão seu primeiro Short.

## O que tem
| Plugin | O que oferece |
|---|---|
| `shorts-research` | busca de tendências, ângulos de ideia |
| `shorts-writing` | ganchos, roteiro, legendas e **crítico de roteiro** |
| `shorts-integrity` | portão de checagem de fatos (por hash), originalidade e variedade |
| `channel-ops` | perfil, criação e revisão independente de canal, revisão de desempenho, launch gate |
| `shorts-pipeline` | o ciclo semanal com portões (Shorts primeiro ou longo primeiro) |
| `shorts-production` | spec JSON → MP4, vozes, filmagem, miniaturas e **comparação de estilos** |
| `distribution` | adaptação para TikTok, comentário fixado pós-publicação |
| `channel-analytics` | painel de métricas, dossiê de provas de trabalho humano |
| `pandora-direction` | direção e kit de colagem local para o estúdio PANDORA (opcional) |
| `agent-handoff` | regras de agente reserva e gancho de passagem entre agentes |

## Custos em uma linha
Voz: Edge TTS grátis (padrão), vozes locais do PANDORA grátis, clone local (Chatterbox) grátis mas descartado por qualidade, ElevenLabs pago (cerca de 650 créditos, ou US$ 0,10, por Short narrado uma vez, valores das notas do projeto: confira o preço atual). Re-renderizar o mesmo roteiro em outro estilo usa o áudio em cache: R$ 0.

## O que não é
Não publica por você, não garante monetização nem alcance, não é opinião jurídica. As regras das plataformas mudam: veja [`knowledge/platform-facts.md`](knowledge/platform-facts.md).

## Licença
MIT para o código e os textos deste repositório; material de terceiros mantém a licença própria ([`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)). English: [`README.md`](README.md).
