#!/usr/bin/env python3
"""Validação: roda o histórico do PRÓPRIO trader-timemachine (history_replay) nos mesmos dados,
sem custos, entrada no fechamento do sinal e sem limite de operações/dia, para comparar com backtest.py.
Uso: python3 compare_skill.py [pasta das skills]  (padrão ~/.claude/skills)"""
import datetime, gzip, os, sys
sk = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.claude/skills")
sys.path.insert(0, os.path.join(sk, "trader-timemachine"))
import timemachine as tm

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
now = datetime.datetime(2026, 11, 29, 12, 0)
print("símbolo  alvo  sessões  sinais  alvo  stop  horário  R_médio")
for tr in (2.0, 1.0):
    tot = []
    for sym in ["SPY", "QQQ", "TSLA", "NVDA", "AAPL", "AMD", "META", "AMZN", "MSFT"]:
        txt = gzip.open(os.path.join(DATA, sym + "-60d5m.json.gz"), "rt").read()
        meta, bars, _ = tm.parse_bars(tm.chart_result(txt, sym), now)
        full, _ = tm.full_sessions(tm.split_sessions(bars), "2026-11-28")
        h = tm.history_replay(full, {"setup": "orb", "or_minutes": 15, "stop_rule": "or_mid", "target_r": tr}, 76)
        tot += h["trades"]
        print("%-6s %4gR %8d %7d %5d %5d %8d %+8.3f" % (sym, tr, h["sessions"], h["triggered"], h["target"],
              h["stop"], h["close"], h["avg_R"] or 0))
    print("TOTAL  %4gR  sinais %d  R médio %+.3f  (sem custos, entrada no fechamento, flat 15:55)\n"
          % (tr, len(tot), sum(t["R"] for t in tot) / len(tot)))
