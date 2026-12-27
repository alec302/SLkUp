import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from datetime import datetime
import asyncio
import httpx
from zoneinfo import ZoneInfo
from urllib.parse import urlparse
from cache import retornar_perfil_steam, guardar_perfil_steam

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
    
    url_misc = "https://api.steampowered.com/IPlayerService/GetProfileItemsEquipped/v1/"
    url_get_misc = "https://cdn.akamai.steamstatic.com/steamcommunity/public/images/"

    params_name = {"key": STEAM_API_KEY, "vanityurl":identifier}

    params_pro = None
    params_games = None

    steam_id = None

    if not identifier.isdigit():

        p = urlparse(identifier)
        pedacos = p.path.strip("/").split("/")


        if p.netloc == "steamcommunity.com":
            
            if len(pedacos[0]) == 2 and len(pedacos) > 1:

                    params_name["vanityurl"] = pedacos[1]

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

            elif len(pedacos[0]) == 8 and len(pedacos) > 1:
                if len(pedacos[1]) == 17:
                    steam_id = pedacos[1]
                else:
                    return templates.TemplateResponse(
                        request,
                        "index.html",
                        {"error":"O Perfil não existe", "identifier":identifier},
                        status_code=404
                )

            
            else:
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
    
    retornar_perfil = retornar_perfil_steam(steam_id)

    if retornar_perfil == None:

        params_pro = {"key": STEAM_API_KEY, "steamids": steam_id}
        params_games = {"key": STEAM_API_KEY, "steamid": steam_id}
        params_misc = {"steamid": steam_id}

        async with httpx.AsyncClient(timeout=12) as client:
        
            resp_pro, resp_gam, resp_misc = await asyncio.gather(
                client.get(url_pro, params=params_pro),
                client.get(url_games, params=params_games),
                client.get(url_misc, params=params_misc)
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
            last_online = datetime.fromtimestamp(ts, tz=ZoneInfo("America/Sao_Paulo"))
            last_online = last_online.strftime("%d/%m/%Y %H:%M") 

        online = p["personastate"]
        
        state = bool(online)

        items_frame = resp_misc.json()["response"].get("avatar_frame", {}).get("image_small", {})
        items_anim_avatar = resp_misc.json()["response"].get("animated_avatar", {}).get("image_small", {})
        items_background = resp_misc.json()["response"].get("mini_profile_background", {}).get("image_large", {})

        full_misc_avatar = None
        full_misc_frame = None
        full_misc_back = None

        if items_frame:
            full_misc_frame = "".join([url_get_misc, items_frame])
        
        if items_anim_avatar:
            full_misc_avatar = "".join([url_get_misc, items_anim_avatar])

        if items_background:
            full_misc_back = "".join([url_get_misc, items_background])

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
                "appid":game["appid"],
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
            "online":state,
            "animated_avatar":full_misc_avatar,
            "frame":full_misc_frame,
            "mini_back":full_misc_back
    }

        return templates.TemplateResponse(request, "profile.html", {"player":profile_dict, "games":game_list})
        
    
    else:
        return templates.TemplateResponse(
            request,
            "profile.html",
            {"player":retornar_perfil["player"], "games":retornar_perfil["games"]},
            status_code=200
        )

@app.get("/news/{appid}")
async def get_news(appid:int):

    news_list = []

    url_news = "https://api.steampowered.com/ISteamNews/GetNewsForApp/v0002/"
    params_news = {"appid":appid, "count":5, "maxlength": 300, "feeds":"steam_community_announcements"}

    async with httpx.AsyncClient(timeout=12) as client:
        
        resp_news = await client.get(url=url_news, params=params_news)

    news = resp_news.json()["appnews"].get("newsitems", [])
    
    for new_s in news:
        img_link = None

        content = new_s["contents"]

        if "{STEAM_CLAN_LOC_IMAGE}" in content:
            sum = content.split(" ", 1)
            if len(sum) > 1:
                img_link = sum[0].replace("{STEAM_CLAN_LOC_IMAGE}", "https://clan.akamai.steamstatic.com/images")
                summary = sum[1]
            else:
                img_link = content.replace("{STEAM_CLAN_LOC_IMAGE}", "https://clan.akamai.steamstatic.com/images")
                summary = None
        
        elif content.startswith("https"):
            sum = content.split(" ", 1)
            if len(sum) > 1:
                summary = sum[1]
                img_link = sum[0]
            else:
                img_link = content
                summary = None

        else:
            summary = content

        news_list.append({
            "title":new_s["title"],
            "url":new_s["url"],
            "date":new_s["date"],
            "summary":summary,
            "image":img_link   
        })

    return news_list
        


    






