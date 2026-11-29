#!/usr/bin/env python3
"""Backtest do rompimento da faixa de abertura (ORB) em candles de 5 min.

Mesma regra do pacote day-trader-skill (trader-entry / trader-exit / trader-timemachine):
  - faixa de abertura = primeiros 15 min (3 candles de 5 min)
  - entrada = primeiro candle de 5 min que FECHA acima da máxima da faixa (compra)
    (variante "ambos os lados": também vende no primeiro fechamento abaixo da mínima)
  - stop = meio da faixa; alvo = 2R (padrão do trader-exit) ou 1R (exemplo do Reel)
  - stop e alvo calculados no fechamento do candle de sinal, ANTES da entrada
  - zerar no horário limite (flat_by), sem posição de um dia para o outro
  - a cada candle o stop é checado antes do alvo (candle que toca os dois = stop)

Diferenças deliberadas (mais conservadoras) em relação ao histórico do timemachine:
  - a ordem a mercado é executada na ABERTURA do candle seguinte ao sinal, + slippage
  - gap através do stop executa na abertura do candle (pior que o stop), + slippage
  - o alvo (ordem limitada) só executa se o preço passar 1 tick além dele
  - taxas e slippage descontados de cada operação

Uso: python3 backtest.py   -> results/*.csv, results/summary.json, RELATORIO.md
Parâmetros fixados antes de rodar (padrões do pacote); nada foi otimizado.
"""

import csv
import datetime
import gzip
import json
import math
import os
import random
import statistics
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "results")

# ------------------------------------------------------------------ mercados e custos (hipóteses)

MARKETS = {
    "EUA": {
        "tz": "America/New_York", "open": "09:30", "or_end": "09:45",
        "last_entry": "15:30", "flat_by": "15:55", "full_last_bar": "15:55",
        "currency": "US$", "tick": 0.01,
    },
    "B3": {
        "tz": "America/Sao_Paulo", "open": "10:00", "or_end": "10:15",
        # pregão 10:00-17:00, call de fechamento ~16:55: zera às 16:45, sem entradas depois de 16:30
        "last_entry": "16:30", "flat_by": "16:45", "full_last_bar": "16:45",
        "currency": "R$", "tick": 0.01,
    },
}

# Ações EUA (corretora sem comissão, ex.: Alpaca paper). Ações inteiras, como o trader-budget.
COST_US = {
    "commission": 0.0,
    "slip_per_share": lambda px: max(0.01, 0.0002 * px),  # entrada a mercado e saída no horário
    "stop_slip_mult": 2.0,                               # stop a mercado escorrega o dobro
    "sec_fee_rate": 27.80 / 1e6,                         # taxa SEC sobre o valor vendido
    "finra_taf": 0.000195, "finra_taf_cap": 9.79,        # por ação vendida
}

# Ações B3 no mercado fracionário (ex.: PETR4F). Spread do fracionário é maior.
COST_B3_STOCK = {
    "corretagem": 0.0,
    "b3_rate": 0.00023,          # emolumentos + liquidação de day trade, ~0,023% por lado (hipótese)
    "slip": 0.02,                # R$/ação por lado (fracionário)
    "stop_slip": 0.03,
}

# Mini-índice WIN (proxy: índice Ibovespa à vista ^BVSP em pontos).
COST_WIN = {
    "point_value": 0.20,         # R$ por ponto por contrato
    "tick": 5,                   # pontos
    "fee_per_contract_side": 0.25,   # emolumentos+registro B3 day trade (hipótese, varia por faixa de volume)
    "corretagem": 0.0,
    "slip_ticks": 1, "stop_slip_ticks": 2,
}

US_SYMBOLS = ["SPY", "QQQ", "TSLA", "NVDA", "AAPL", "AMD", "META", "AMZN", "MSFT"]
B3_STOCKS = ["PETR4.SA", "VALE3.SA", "ITUB4.SA", "BBDC4.SA", "BBAS3.SA", "BOVA11.SA"]

ACCOUNT = {
    "EUA": {"capital": 1000.0, "max_loss": 10.0, "pos_cap_pct": 0.75, "cash_buffer_pct": 0.10, "max_trades_day": 3},
    "B3acoes": {"capital": 1000.0, "max_loss": 10.0, "pos_cap_pct": 0.75, "cash_buffer_pct": 0.10, "max_trades_day": 3},
    # max_loss: o limite do trader-risk aplicado ao WIN (10% do capital por operação, já agressivo)
    "WIN": {"capital": 1000.0, "contracts": 1, "margin_per_contract": 150.0, "max_loss": 100.0},
}

# ------------------------------------------------------------------ dados


def hm(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def load_sessions(sym, market):
    """{date: [bar,...]} com candles do pregão regular, em ordem. bar = dict(t, m, o, h, l, c)."""
    name = sym.replace("^", "IDX_").upper()
    with gzip.open(os.path.join(DATA, name + "-60d5m.json.gz"), "rt", encoding="utf-8") as fh:
        res = json.load(fh)["chart"]["result"][0]
    tz = ZoneInfo(MARKETS[market]["tz"])
    q = res["indicators"]["quote"][0]
    o0, flat = hm(MARKETS[market]["open"]), hm(MARKETS[market]["full_last_bar"])
    days = {}
    for i, ts in enumerate(res["timestamp"]):
        o, h, l, c = (q[k][i] for k in ("open", "high", "low", "close"))
        if None in (o, h, l, c) or ts % 300:
            continue
        d = datetime.datetime.fromtimestamp(ts, tz)
        m = d.hour * 60 + d.minute
        if m < o0:
            continue
        days.setdefault(d.date().isoformat(), []).append(
            {"t": d.strftime("%H:%M"), "m": m, "o": o, "h": h, "l": l, "c": c})
    out, skipped = {}, []
    for day, bars in sorted(days.items()):
        bars.sort(key=lambda b: b["m"])
        if bars[-1]["m"] < flat:          # meio pregão / dia incompleto: fora, como no timemachine
            skipped.append(day)
            continue
        out[day] = bars
    return out, skipped


# ------------------------------------------------------------------ regra


def rnd_tick(x, tick, down):
    n = x / tick
    return round((math.floor(n + 1e-9) if down else math.ceil(n - 1e-9)) * tick, 6)


def orb_signal(bars, market, sides, tick):
    """Primeiro sinal do dia. Retorna dict com side, sinal, stop/alvo base (1R) ou None."""
    mk = MARKETS[market]
    o0, oe, le = hm(mk["open"]), hm(mk["or_end"]), hm(mk["last_entry"])
    rng = [b for b in bars if o0 <= b["m"] < oe]
    if len(rng) < 2:
        return None, "faixa incompleta"
    oh, ol = max(b["h"] for b in rng), min(b["l"] for b in rng)
    mid = (oh + ol) / 2
    for idx, b in enumerate(bars):
        if b["m"] < oe:
            continue
        if b["m"] + 5 > le:          # o candle de sinal precisa fechar até o último horário de entrada
            break
        side = None
        if "buy" in sides and b["c"] > oh:
            side = "buy"
        elif "sell" in sides and b["c"] < ol:
            side = "sell"
        if side:
            return {"side": side, "idx": idx, "signal_t": b["t"], "signal_close": b["c"],
                    "or_high": oh, "or_low": ol,
                    "stop": rnd_tick(mid, tick, down=(side == "buy"))}, None
    return None, "sem rompimento"


def run_trade(bars, sig, target_r, market, tick, slip_fn, stop_slip_fn, target_through):
    """Executa a operação candle a candle. Retorna dict de execução em preço (por unidade)."""
    mk = MARKETS[market]
    flat = hm(mk["flat_by"])
    long = sig["side"] == "buy"
    ref = sig["signal_close"]                      # preço do plano (fechamento do sinal)
    stop = sig["stop"]
    risk_plan = (ref - stop) if long else (stop - ref)
    if risk_plan <= 0:
        return None
    target = rnd_tick(ref + target_r * risk_plan, tick, down=False) if long else \
        rnd_tick(ref - target_r * risk_plan, tick, down=True)
    nxt = sig["idx"] + 1
    if nxt >= len(bars) or bars[nxt]["m"] >= flat:
        return None
    eb = bars[nxt]
    fill_raw = eb["o"]
    # se abrir já além do stop, o bracket sai no stop logo no candle de entrada (tratado abaixo)
    entry = fill_raw + slip_fn(fill_raw) if long else fill_raw - slip_fn(fill_raw)
    exit_px, reason, exit_t = None, None, None
    for j in range(nxt, len(bars)):
        b = bars[j]
        if b["m"] >= flat:
            px = b["o"]
            exit_px = px - slip_fn(px) if long else px + slip_fn(px)
            reason, exit_t = "horário", b["t"]
            break
        # no candle de entrada, só o trecho depois da abertura conta (usamos o candle todo: conservador p/ stop)
        if long:
            if b["l"] <= stop:
                base = min(stop, b["o"]) if j > nxt else min(stop, entry)
                exit_px, reason, exit_t = base - stop_slip_fn(base), "stop", b["t"]
                break
            if b["h"] >= target + target_through and j >= nxt:
                exit_px, reason, exit_t = target, "alvo", b["t"]
                break
        else:
            if b["h"] >= stop:
                base = max(stop, b["o"]) if j > nxt else max(stop, entry)
                exit_px, reason, exit_t = base + stop_slip_fn(base), "stop", b["t"]
                break
            if b["l"] <= target - target_through:
                exit_px, reason, exit_t = target, "alvo", b["t"]
                break
    if exit_px is None:                     # sem candle no horário limite: sai no último fechamento
        b = bars[-1]
        exit_px = b["c"] - slip_fn(b["c"]) if long else b["c"] + slip_fn(b["c"])
        reason, exit_t = "horário", b["t"]
    return {"plan_entry": ref, "entry": entry, "entry_t": eb["t"], "stop": stop, "target": target,
            "risk_plan": risk_plan, "exit": exit_px, "exit_t": exit_t, "reason": reason,
            "raw_entry": fill_raw}


# ------------------------------------------------------------------ por mercado


def size_shares(acct, price, risk):
    a = ACCOUNT[acct]
    by_loss = math.floor(a["max_loss"] / risk) if risk > 0 else 0
    by_cap = math.floor(a["capital"] * a["pos_cap_pct"] / price)
    by_cash = math.floor(a["capital"] * (1 - a["cash_buffer_pct"]) / price)
    return max(0, min(by_loss, by_cap, by_cash))


def backtest_stocks(symbols, market, acct, target_r, free=False):
    tick = MARKETS[market]["tick"]
    if market == "EUA":
        c = COST_US
        slip = c["slip_per_share"]
        sslip = lambda px: c["stop_slip_mult"] * c["slip_per_share"](px)
    else:
        c = COST_B3_STOCK
        slip = lambda px: c["slip"]
        sslip = lambda px: c["stop_slip"]
    if free:                                     # variante sem custos, para medir o peso das taxas
        slip = sslip = lambda px: 0.0
    cands, notes = [], {}
    for sym in symbols:
        sess, skipped = load_sessions(sym, market)
        notes[sym] = {"sessoes": len(sess), "fora": skipped}
        for day, bars in sess.items():
            sig, why = orb_signal(bars, market, ("buy",), tick)
            if not sig:
                continue
            ex = run_trade(bars, sig, target_r, market, tick, slip, sslip, tick)
            if ex:
                cands.append(dict(ex, symbol=sym, date=day, side="buy", signal_t=sig["signal_t"],
                                  or_high=sig["or_high"], or_low=sig["or_low"]))
    # regras de risco do trader-risk: no máximo N operações por dia, por ordem de horário
    cands.sort(key=lambda x: (x["date"], x["entry_t"], symbols.index(x["symbol"])))
    trades, per_day, skipped_rule = [], {}, 0
    for x in cands:
        n = per_day.get(x["date"], 0)
        if n >= ACCOUNT[acct]["max_trades_day"]:
            skipped_rule += 1
            continue
        qty = size_shares(acct, x["plan_entry"], x["risk_plan"])
        if qty == 0:
            skipped_rule += 1
            continue
        per_day[x["date"]] = n + 1
        gross = (x["exit"] - x["entry"]) * qty            # já inclui slippage
        if market == "EUA":
            sell_notional = x["exit"] * qty
            fees = c["commission"] * 2 + sell_notional * c["sec_fee_rate"] + min(c["finra_taf"] * qty, c["finra_taf_cap"])
        else:
            fees = c["corretagem"] * 2 + (x["entry"] + x["exit"]) * qty * c["b3_rate"]
        if free:
            fees = 0.0
        net = gross - fees
        trades.append(dict(x, qty=qty, gross=gross, fees=fees, net=net,
                           R_net=net / (x["risk_plan"] * qty)))
    return trades, notes, len(cands), skipped_rule


def backtest_win(target_r, sides, free=False, max_loss=None):
    c = COST_WIN
    tick = c["tick"]
    pv, n = c["point_value"], ACCOUNT["WIN"]["contracts"]
    slip = lambda px: c["slip_ticks"] * tick
    sslip = lambda px: c["stop_slip_ticks"] * tick
    if free:
        slip = sslip = lambda px: 0.0
    blocked = 0
    sess, skipped = load_sessions("^BVSP", "B3")
    trades = []
    for day, bars in sess.items():
        sig, why = orb_signal(bars, "B3", sides, tick)
        if not sig:
            continue
        ex = run_trade(bars, sig, target_r, "B3", tick, slip, sslip, tick)
        if not ex:
            continue
        if max_loss is not None and ex["risk_plan"] * pv * n > max_loss:   # trader-risk: perda no stop > limite
            blocked += 1
            continue
        pts = (ex["exit"] - ex["entry"]) if sig["side"] == "buy" else (ex["entry"] - ex["exit"])
        gross = pts * pv * n
        fees = 0.0 if free else (c["fee_per_contract_side"] * 2 + c["corretagem"] * 2) * n
        net = gross - fees
        trades.append(dict(ex, symbol="WIN (proxy ^BVSP)", date=day, side=sig["side"], signal_t=sig["signal_t"],
                           or_high=sig["or_high"], or_low=sig["or_low"], qty=n, points=pts,
                           gross=gross, fees=fees, net=net, R_net=net / (ex["risk_plan"] * pv * n)))
    return trades, {"^BVSP": {"sessoes": len(sess), "fora": skipped}}, blocked


# ------------------------------------------------------------------ métricas


def summarize(trades, capital, seed=19):
    if not trades:
        return {"operacoes": 0}
    nets = [t["net"] for t in trades]
    wins = [x for x in nets if x > 0]
    losses = [x for x in nets if x <= 0]
    eq, peak, mdd, mdd_at = 0.0, 0.0, 0.0, None
    for t in trades:
        eq += t["net"]
        peak = max(peak, eq)
        if peak - eq > mdd:
            mdd, mdd_at = peak - eq, t["date"]
    by_day = {}
    for t in trades:
        by_day[t["date"]] = by_day.get(t["date"], 0.0) + t["net"]
    worst_day = min(by_day.items(), key=lambda kv: kv[1])
    best_day = max(by_day.items(), key=lambda kv: kv[1])
    streak = cur = 0
    for x in nets:
        cur = cur + 1 if x <= 0 else 0
        streak = max(streak, cur)
    Rs = [t["R_net"] for t in trades]
    rng = random.Random(seed)
    boots = sorted(statistics.mean(rng.choice(Rs) for _ in Rs) for _ in range(5000))
    reasons = {}
    for t in trades:
        reasons[t["reason"]] = reasons.get(t["reason"], 0) + 1
    gp, gl = sum(wins), -sum(losses)
    return {
        "operacoes": len(trades), "dias_com_operacao": len(by_day),
        "acertos": len(wins), "taxa_acerto": len(wins) / len(trades),
        "saidas": reasons,
        "bruto": sum(t["gross"] for t in trades), "taxas": sum(t["fees"] for t in trades),
        "liquido": sum(nets), "liquido_pct_capital": sum(nets) / capital,
        "media_ganho": statistics.mean(wins) if wins else 0.0,
        "media_perda": statistics.mean(losses) if losses else 0.0,
        "profit_factor": (gp / gl) if gl > 0 else None,
        "expectativa_R": statistics.mean(Rs),
        "expectativa_R_IC95": (boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots))]),
        "pior_dia": worst_day, "melhor_dia": best_day,
        "drawdown_max": mdd, "drawdown_max_pct_capital": mdd / capital, "drawdown_fundo_em": mdd_at,
        "maior_seq_perdas": streak,
    }


def ir_daytrade_b3(trades):
    """IR de day trade B3: 20% sobre o lucro líquido do mês, prejuízo compensa meses seguintes."""
    months = {}
    for t in trades:
        months[t["date"][:7]] = months.get(t["date"][:7], 0.0) + t["net"]
    carry, ir = 0.0, 0.0
    detail = []
    for m in sorted(months):
        base = months[m] + carry
        tax = 0.2 * base if base > 0 else 0.0
        carry = base if base < 0 else 0.0
        ir += tax
        detail.append((m, months[m], tax))
    return ir, detail


# ------------------------------------------------------------------ saída


FIELDS = ["date", "symbol", "side", "signal_t", "or_low", "or_high", "plan_entry", "stop", "target",
          "entry_t", "entry", "exit_t", "exit", "reason", "qty", "gross", "fees", "net", "R_net"]


def write_csv(path, trades):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for t in trades:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in t.items()})


def main():
    os.makedirs(OUT, exist_ok=True)
    runs = {}
    win_max_loss = ACCOUNT["WIN"]["max_loss"]
    for tr in (2.0, 1.0):
        tag = "%gR" % tr
        for free in (False, True):
            sfx = tag + ("_sem_custos" if free else "")
            t, notes, n_sig, n_rule = backtest_stocks(US_SYMBOLS, "EUA", "EUA", tr, free)
            runs["EUA_acoes_" + sfx] = {"trades": t, "capital": ACCOUNT["EUA"]["capital"], "cur": "US$",
                                        "notes": notes, "sinais": n_sig, "bloqueados_regra": n_rule}
            t, notes, n_sig, n_rule = backtest_stocks(B3_STOCKS, "B3", "B3acoes", tr, free)
            runs["B3_fracionario_" + sfx] = {"trades": t, "capital": ACCOUNT["B3acoes"]["capital"], "cur": "R$",
                                             "notes": notes, "sinais": n_sig, "bloqueados_regra": n_rule}
            for sides, lab in ((("buy",), "compra"), (("buy", "sell"), "compra_venda")):
                for ml, mlab in ((None, ""), (win_max_loss, "_filtro_risco")):
                    t, notes, blk = backtest_win(tr, sides, free, ml)
                    runs["WIN_%s%s_%s" % (lab, mlab, sfx)] = {
                        "trades": t, "capital": ACCOUNT["WIN"]["capital"], "cur": "R$", "notes": notes,
                        "bloqueados_regra": blk}
    summary = {}
    for name, r in runs.items():
        write_csv(os.path.join(OUT, name + ".csv"), r["trades"])
        s = summarize(r["trades"], r["capital"])
        if name.startswith(("B3", "WIN")):
            ir, det = ir_daytrade_b3(r["trades"])
            s["ir_daytrade_20pct"] = ir
            s["liquido_apos_ir"] = s.get("liquido", 0.0) - ir
            s["ir_por_mes"] = det
        s.update({k: r[k] for k in ("sinais", "bloqueados_regra") if k in r})
        s["moeda"], s["capital"] = r["cur"], r["capital"]
        s["periodo"] = (r["trades"][0]["date"], r["trades"][-1]["date"]) if r["trades"] else None
        s["sessoes"] = {k: v["sessoes"] for k, v in r["notes"].items()}
        s["sessoes_fora"] = sorted({d for v in r["notes"].values() for d in v["fora"]})
        summary[name] = s
    with open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False, default=str)
    for name, s in summary.items():
        if not s.get("operacoes"):
            print(name, "sem operações")
            continue
        print("%-26s n=%3d acerto=%5.1f%% liq=%s%9.2f (%+.1f%%) R=%+.3f IC95=[%+.2f,%+.2f] PF=%s pior_dia=%s %.2f DD=%.2f (%.1f%%)"
              % (name, s["operacoes"], 100 * s["taxa_acerto"], s["moeda"], s["liquido"], 100 * s["liquido_pct_capital"],
                 s["expectativa_R"], *s["expectativa_R_IC95"],
                 "%.2f" % s["profit_factor"] if s["profit_factor"] else "-",
                 s["pior_dia"][0], s["pior_dia"][1], s["drawdown_max"], 100 * s["drawdown_max_pct_capital"]))


if __name__ == "__main__":
    main()
