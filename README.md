# Steam Lookup

Aplicação web que mostra o perfil de um jogador da Steam, os jogos das últimas 2 semanas e as conquistas de cada um, a partir do SteamID64.

## Tecnologias

- Python e FastAPI
- httpx e asyncio
- Jinja2, Tailwind CSS e DaisyUI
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

## Limitações

- Jogos e conquistas só aparecem se o perfil permitir a visualização pública desses dados.
- A busca aceita apenas o SteamID64, não o nome de usuário.

Projeto sem vínculo com a Valve.
