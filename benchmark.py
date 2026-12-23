"""Compara o tempo do /profile nas duas versões.

Uso: uv run benchmark.py SEU_STEAM_ID
Antes, deixe rodando:
  porta 8000 -> main.py        (async)
  porta 8001 -> main_antes.py  (em fila)
"""
import statistics
import sys
import time

import httpx

RODADAS = 15
VERSOES = {
    "antes (em fila)": "http://127.0.0.1:8001/profile",
    "depois (async)": "http://127.0.0.1:8000/profile",
}


def medir(url, steam_id):
    inicio = time.perf_counter()
    resp = httpx.get(url, params={"steam_id": steam_id}, timeout=60)
    tempo = time.perf_counter() - inicio
    resp.raise_for_status()  
    return tempo


if len(sys.argv) != 2:
    sys.exit("Uso: uv run benchmark.py SEU_STEAM_ID")
steam_id = sys.argv[1]

# aquecimento: 
for url in VERSOES.values():
    medir(url, steam_id)

tempos = {nome: [] for nome in VERSOES}
for i in range(RODADAS):
    # alterna as versões, para as duas pegarem a mesma internet
    for nome, url in VERSOES.items():
        tempos[nome].append(medir(url, steam_id))
    print(f"rodada {i + 1}/{RODADAS}")

print(f"\n{'versão':<18}{'mediana':>10}{'menor':>10}{'maior':>10}")
for nome, t in tempos.items():
    print(f"{nome:<18}{statistics.median(t):>8.2f} s{min(t):>8.2f} s{max(t):>8.2f} s")

antes, depois = (statistics.median(t) for t in tempos.values())
print(f"\n{antes / depois:.1f}x mais rápido ({(1 - depois / antes) * 100:.0f}% menos tempo)")
