import json
import sqlite3
import time
from contextlib import closing

def guardar_perfil_steam(steam_id, profile_dict, game_dict):

    dados = {"player": profile_dict, "games": game_dict}

    with closing(sqlite3.connect("/tmp/steam.db")) as db:
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS cache (chave TEXT PRIMARY KEY, valor TEXT, salvo_em REAL)")
            db.execute("INSERT OR REPLACE INTO cache VALUES (?, ?, ?)", (steam_id, json.dumps(dados), time.time())) 

def retornar_perfil_steam(steam_id):
    TTL = 300 # segundos
    dicts = None

    with closing(sqlite3.connect("/tmp/steam.db")) as db:
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS cache (chave TEXT PRIMARY KEY, valor TEXT, salvo_em REAL)")
            linha = db.execute("SELECT valor, salvo_em FROM cache WHERE chave = ?", (steam_id,)).fetchone()
    
    if linha and time.time() - linha[1] < TTL:
        dicts = json.loads(linha[0])

    return dicts
