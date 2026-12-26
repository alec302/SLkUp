# Steam Lookup

Aplicação web que mostra o perfil de um jogador da Steam, os jogos das últimas 2 semanas e as conquistas de cada um.

Acesse: https://steamlookup.vercel.app

A busca aceita o SteamID64, o nome da URL personalizada ou o link do perfil.

## Tecnologias

- Python e FastAPI
- httpx e asyncio
- Jinja2, Tailwind CSS, DaisyUI e WebGL
- Steam Web API

## Como rodar

Você precisa do [uv](https://docs.astral.sh/uv/) e de uma [chave da Steam Web API](https://steamcommunity.com/dev/apikey).

1. Instale as dependências:

   ```bash
   uv sync
   ```

2. Crie um arquivo `.env` na raiz do projeto:

   ```
   STEAM_API_KEY=sua_chave
   ```

3. Inicie o servidor:

   ```bash
   uv run fastapi dev main.py
   ```

4. Acesse http://127.0.0.1:8000

## Como funciona

Cada busca faz as chamadas à Steam em duas rodadas:

1. Perfil e lista de jogos recentes, em paralelo.
2. Conquistas de todos os jogos, em paralelo. Esta rodada depende da primeira, porque precisa do `appid` de cada jogo.

Assim, o tempo de resposta depende da chamada mais lenta de cada rodada, e não da soma de todas.

Quando a busca usa o nome da URL personalizada, uma chamada anterior converte esse nome no SteamID64.

## Desempenho

Tempo de carregamento da página de perfil, antes e depois de paralelizar as chamadas:

| Versão | Mediana | Menor | Maior |
|---|---|---|---|
| Em fila (requests) | 2,40 s | 2,06 s | 2,72 s |
| Em paralelo (asyncio e httpx) | 0,70 s | 0,65 s | 1,05 s |

A mediana caiu 71% (3,4 vezes mais rápido). Foram 15 medições de cada versão, alternadas, com o mesmo perfil e a Steam Web API real.

Para repetir o teste, rode cada versão em um terminal e o script em um terceiro:

```bash
uv run fastapi run main.py --port 8000
uv run fastapi run main_antes.py --port 8001
uv run benchmark.py SEU_STEAM_ID
```

## Limitações

- Jogos e conquistas só aparecem se o perfil permitir a visualização pública desses dados.
- A busca não encontra pelo nome de exibição, porque ele pode se repetir entre contas.

Projeto sem vínculo com a Valve.
