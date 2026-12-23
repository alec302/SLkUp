import os
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from datetime import datetime
from datetime import timezone

app = FastAPI()

load_dotenv()
STEAM_API_KEY = os.getenv("STEAM_API_KEY")

templates = Jinja2Templates(directory="templates")  # where the HTML files live

# 1. the browser asks for /hello/Alec, so name = "Alec"
@app.get("/hello/{name}", response_class=HTMLResponse)
def hello(request: Request, name: str):
    # 2. build the dict and hand it to the template
    return templates.TemplateResponse(
        request,
        "hello.html",       # which template to use
        {"name": name},     # what goes in the blanks
    )

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request, "index.html", {})

@app.get("/profile", response_class=HTMLResponse)
def get_profile_info(request: Request, steam_id:str):
    url = "https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v0002/"
    url_games= "https://api.steampowered.com/IPlayerService/GetRecentlyPlayedGames/v0001/"
    url_achievements = "https://api.steampowered.com/ISteamUserStats/GetPlayerAchievements/v0001/"
    params = {"key": STEAM_API_KEY, "steamids": steam_id}
    params_games = {"key": STEAM_API_KEY, "steamid": steam_id}

    if len(steam_id) != 17:
            return templates.TemplateResponse(
                    request, 
                    "index.html",
                    {"error":"Steam ID deve ter 17 caractéres", "steam_id":steam_id}, 
                    status_code=400
            ) 

    resp = requests.get(url, params=params, timeout=12)
    resp.raise_for_status()

    players = resp.json()["response"]["players"]

    if not players:
        return templates.TemplateResponse(
                request, 
                "index.html",
                {"error":"Perfil não encontrado", "steam_id":steam_id}, 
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

    resp_gam = requests.get(url_games, params=params_games, timeout=12)
    resp_gam.raise_for_status()

    games = resp_gam.json()["response"].get("games", [])

    game_list = []

    for game in games:
        done = 0
        total = 0
        achievements_list = []

        params_achievements = {"key": STEAM_API_KEY, "steamid": steam_id, "appid":game["appid"]}
        resp_ach = requests.get(url_achievements, params=params_achievements, timeout=12)

        achievements = resp_ach.json()["playerstats"].get("achievements", [])

        for achievement in achievements:
            if bool(achievement["achieved"]):
                done+=1
            
            achievements_list.append({
                "apiname":achievement["apiname"],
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
