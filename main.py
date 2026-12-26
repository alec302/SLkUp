import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from datetime import datetime
from datetime import timezone
import asyncio
import httpx

app = FastAPI()

load_dotenv()
STEAM_API_KEY = os.getenv("STEAM_API_KEY")

templates = Jinja2Templates(directory="templates")

@app.get("/hello/{name}", response_class=HTMLResponse)
def hello(request: Request, name: str):
    return templates.TemplateResponse(
        request,
        "hello.html",       
        {"name": name},     
    )

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request, "index.html", {})

@app.get("/profile", response_class=HTMLResponse)
async def get_profile_info(request: Request, identifier:str):

    url_name = "https://api.steampowered.com/ISteamUser/ResolveVanityURL/v1/"
    url_pro = "https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v0002/"
    url_games= "https://api.steampowered.com/IPlayerService/GetRecentlyPlayedGames/v0001/"
    url_achievements = "https://api.steampowered.com/ISteamUserStats/GetPlayerAchievements/v0001/"

    params_name = {"key": STEAM_API_KEY, "vanityurl":identifier}

    params_pro = None
    params_games = None

    steam_id = None

    if not identifier.isdigit():

        if "https" in identifier:

            link_id = identifier.split("/")

            if link_id[4].isdigit():

                steam_id = link_id[4]
            
            else:

                params_name["vanityurl"] = link_id[4]

                async with httpx.AsyncClient(timeout=12) as client:
                    resp_name = await client.get(url_name, params=params_name)

                    steam_id = resp_name.json()["response"].get("steamid")
                    success = resp_name.json()["response"]["success"]
        
                if success != 1:
                    return templates.TemplateResponse(
                        request,
                        "index.html",
                        {"error":"O Perfil não existe", "identifier":identifier},
                        status_code=404
                )     

        else:    
            async with httpx.AsyncClient(timeout=12) as client:
                resp_name = await client.get(url_name, params=params_name)

                steam_id = resp_name.json()["response"].get("steamid")
                success = resp_name.json()["response"]["success"]
        
            if success != 1:
                return templates.TemplateResponse(
                    request,
                    "index.html",
                    {"error":"O Perfil não existe", "identifier":identifier},
                    status_code=404
            )   

    elif len(identifier) != 17:
        return templates.TemplateResponse(
                request, 
                "index.html",
                {"error":"Steam ID deve ter 17 caractéres", "identifier":identifier}, 
                status_code=400
        )
    
    else:
        steam_id = identifier

    params_pro = {"key": STEAM_API_KEY, "steamids": steam_id}
    params_games = {"key": STEAM_API_KEY, "steamid": steam_id}

    async with httpx.AsyncClient(timeout=12) as client:
    
        resp_pro, resp_gam = await asyncio.gather(
            client.get(url_pro, params=params_pro),
            client.get(url_games, params=params_games)
        )

    resp_pro.raise_for_status()
    resp_gam.raise_for_status()

    players = resp_pro.json()["response"]["players"]

    if not players:
        return templates.TemplateResponse(
                request, 
                "index.html",
                {"error":"Perfil não encontrado", "identifier":steam_id}, 
                status_code=404
        )

    p = players[0]
    
    ts = p.get("lastlogoff")

    last_online = None
    if ts is not None:
        last_online = datetime.fromtimestamp(ts, tz=timezone.utc)
        last_online = last_online.strftime("%d/%m/%Y %H:%M") 

    online = p["personastate"]
    
    state = bool(online)

    games = resp_gam.json()["response"].get("games", [])

    async with httpx.AsyncClient(timeout=12) as client:
        tarefas = []

        for game in games:
            params_achievements = {"key": STEAM_API_KEY, "steamid": steam_id, "appid":game["appid"], "l":"brazilian"}
            tarefas.append(client.get(url_achievements, params=params_achievements))
        respostas = await asyncio.gather(*tarefas)

    game_list = []

    for game, resp_ach in zip(games, respostas):
        done = 0
        achievements_list = []

        achievements = resp_ach.json()["playerstats"].get("achievements", [])

        for achievement in achievements:
            if bool(achievement["achieved"]):
                done+=1
            
            achievements_list.append({
                "name":achievement.get("name", achievement["apiname"]),
                "achieved":bool(achievement["achieved"]),
                "unlock_time":achievement["unlocktime"]
    })
        time_2weeks = round(game["playtime_2weeks"] / 60, 1)  
        time_alltime = round(game["playtime_forever"] / 60, 1)
        game_list.append({
            "name":game["name"],
            "icon":f"https://media.steampowered.com/steamcommunity/public/images/apps/{game['appid']}/{game['img_icon_url']}.jpg",
            "hours_2weeks":time_2weeks,
            "hours_total":time_alltime,
            "ach_achieved":done,
            "total_game_achievements":len(achievements),
            "achievements":achievements_list
        })
                  

    profile_dict = {
        "name":p["personaname"],
        "avatar":p["avatarfull"],
        "profile_url":p["profileurl"],
        "last_online":last_online,
        "online":state
    }

    return templates.TemplateResponse(request, "profile.html", {"player":profile_dict, "games":game_list})





