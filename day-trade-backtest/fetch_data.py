#!/usr/bin/env python3
"""Baixa 60 dias de candles de 5 min do Yahoo (mesmo endpoint do trader-timemachine).
Uso: python3 fetch_data.py SPY TSLA PETR4.SA ^BVSP ...   -> data/<SIMBOLO>-60d5m.json.gz"""
import gzip, json, os, sys, time, urllib.parse, urllib.request

UA = "Mozilla/5.0 (compatible; day-trader-skill/2.0)"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

def fetch(sym):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/%s?range=60d&interval=5m" % urllib.parse.quote(sym)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        txt = r.read().decode("utf-8")
    res = json.loads(txt)["chart"]["result"][0]
    name = sym.replace("^", "IDX_").upper()
    with gzip.open(os.path.join(OUT, name + "-60d5m.json.gz"), "wt", encoding="utf-8") as fh:
        fh.write(txt)
    print(sym, len(res.get("timestamp") or []), "candles")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for s in sys.argv[1:]:
        fetch(s)
        time.sleep(1.0)
