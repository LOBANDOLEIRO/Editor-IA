#!/usr/bin/env python3
"""Gera RELATORIO.md a partir de results/ (rode backtest.py antes)."""
import csv
import json
import os

import backtest as bt

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
S = json.load(open(os.path.join(RES, "summary.json"), encoding="utf-8"))


def rows(name):
    with open(os.path.join(RES, name + ".csv"), encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def money(v, cur):
    s = "%s %s" % (cur, format(abs(v), ",.2f").replace(",", "X").replace(".", ",").replace("X", "."))
    return ("−" if v < 0 else "+") + s if v else s


def pct(v):
    return ("%+.1f %%" % (100 * v)).replace(".", ",").replace("-", "−")


def num(v, d=2):
    return ("%.*f" % (d, v)).replace(".", ",").replace("-", "−")


def breakdown(name):
    """bruto sem custos, slippage, taxas, líquido (mesmo conjunto de operações nas duas rodadas)."""
    s = S[name]
    cost_rows, free_rows = rows(name), rows(name + "_sem_custos")
    same = [(r["date"], r["symbol"]) for r in cost_rows] == [(r["date"], r["symbol"]) for r in free_rows]
    gross_free = sum(float(r["net"]) for r in free_rows)
    gross_slip = sum(float(r["gross"]) for r in cost_rows)
    fees = sum(float(r["fees"]) for r in cost_rows)
    return gross_free, gross_free - gross_slip, fees, s["liquido"], same


def main_row(label, name):
    s = S[name]
    cur = s["moeda"]
    gf, slip, fees, net, same = breakdown(name)
    lo, hi = s["expectativa_R_IC95"]
    return ("| %s | %d | %s | %s | %s | %s | **%s** (%s) | %s [%s; %s] | %s | %s (%s) | %s (%s) | %d |" % (
        label, s["operacoes"], pct(s["taxa_acerto"]).replace("+", ""), money(gf, cur), money(-slip, cur),
        money(-fees, cur), money(net, cur), pct(s["liquido_pct_capital"]),
        num(s["expectativa_R"], 3), num(lo), num(hi),
        num(s["profit_factor"]) if s["profit_factor"] else "—",
        money(s["pior_dia"][1], cur), s["pior_dia"][0],
        money(-s["drawdown_max"], cur), pct(-s["drawdown_max_pct_capital"]), s["maior_seq_perdas"]))


HEAD = ("| cenário | operações | acerto | bruto sem custos | slippage | taxas | líquido (% capital) | "
        "expectativa R/op [IC 95 %] | profit factor | pior dia | drawdown máx. (% capital) | maior seq. de perdas |\n"
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")


def trade_table(name, cur, points=False):
    out = ["| # | data | ativo | lado | sinal | entrada | stop | alvo | saída | motivo | qtd | líquido | R líq. |",
           "|---:|---|---|---|---|---|---:|---:|---|---|---:|---:|---:|"]
    d = 0 if points else 2
    for i, r in enumerate(rows(name), 1):
        f = lambda k: num(float(r[k]), d)
        out.append("| %d | %s | %s | %s | %s | %s @ %s | %s | %s | %s @ %s | %s | %s | %s | %s |" % (
            i, r["date"], r["symbol"].replace(".SA", ""), "compra" if r["side"] == "buy" else "venda",
            r["signal_t"], r["entry_t"], f("entry"), f("stop"), f("target"), r["exit_t"], f("exit"),
            r["reason"], r["qty"], money(float(r["net"]), cur), num(float(r["R_net"]))))
    return "\n".join(out)


def sens_table():
    lines = ["| limite de perda por operação (1 WIN) | só compra 2R | só compra 1R | compra+venda 2R | compra+venda 1R |",
             "|---|---|---|---|---|"]
    for ml in (60, 80, 100, 120, 150, 200, 300, None):
        cells = []
        for sides, tr in ((("buy",), 2.0), (("buy",), 1.0), (("buy", "sell"), 2.0), (("buy", "sell"), 1.0)):
            t, _, _ = bt.backtest_win(tr, sides, False, ml)
            s = bt.summarize(t, 1000.0)
            cells.append("n=%d, %s" % (s.get("operacoes", 0), money(s.get("liquido", 0.0), "R$")))
        lines.append("| %s | %s |" % ("sem limite" if ml is None else "R$ %d" % ml, " | ".join(cells)))
    return "\n".join(lines)


def main():
    e2, b2, w2, wf2 = (S[k] for k in ("EUA_acoes_2R", "B3_fracionario_2R", "WIN_compra_2R",
                                      "WIN_compra_filtro_risco_2R"))
    md = []
    A = md.append
    A("# Backtest: rompimento da faixa de abertura (ORB) com a day-trader-skill")
    A("")
    A("Estudo **simulado** (paper). Nenhuma ordem foi enviada. Não é recomendação de investimento.")
    A("Dados: Yahoo Finance, candles de 5 min dos últimos 60 pregões (EUA: %s a %s; B3: %s a %s), "
      "baixados em 29/11/2026 e guardados em `data/` para que tudo possa ser repetido."
      % (e2["periodo"][0], e2["periodo"][1], b2["periodo"][0], b2["periodo"][1]))
    A("")
    A("## Resumo")
    A("")
    A("- **Ações dos EUA** (9 papéis líquidos, US$ 1.000, risco de US$ 10 por operação, alvo 2R): %d operações, "
      "acerto de %s, resultado líquido de **%s (%s)**, pior dia %s, drawdown máximo %s."
      % (e2["operacoes"], pct(e2["taxa_acerto"]).replace("+", ""), money(e2["liquido"], "US$"),
         pct(e2["liquido_pct_capital"]), money(e2["pior_dia"][1], "US$"), money(-e2["drawdown_max"], "US$")))
    A("- **B3, ações no fracionário** (6 papéis, R$ 1.000, risco de R$ 10 por operação, alvo 2R): %d operações, "
      "acerto de %s, líquido de **%s (%s)**, drawdown máximo %s. Aqui os custos pesam mais: sem eles o "
      "resultado seria %s." % (b2["operacoes"], pct(b2["taxa_acerto"]).replace("+", ""),
                              money(b2["liquido"], "R$"), pct(b2["liquido_pct_capital"]),
                              money(-b2["drawdown_max"], "R$"), money(S["B3_fracionario_2R_sem_custos"]["liquido"], "R$")))
    A("- **Mini-índice WIN** (proxy: Ibovespa à vista, 1 contrato, R$ 1.000): a regra do pacote (stop no meio da "
      "faixa) arrisca de R$ 55 a R$ 2.260 por contrato. Sem filtro de risco: %d operações, **%s**, drawdown de "
      "%s, ou seja, **%s do capital: a conta quebraria** antes do fim do teste."
      % (w2["operacoes"], money(w2["liquido"], "R$"), money(-w2["drawdown_max"], "R$"),
         pct(w2["drawdown_max_pct_capital"]).replace("+", "")))
    A("- Com o limite de perda do trader-risk (R$ 100 por operação) o WIN sobra com só **%d operações em 60 "
      "pregões** e resultado de %s. É uma amostra pequena demais para concluir algo, e o valor do limite foi "
      "escolhido depois de ver os dados (veja a tabela de sensibilidade)." % (wf2["operacoes"], money(wf2["liquido"], "R$")))
    A("- O próprio Time Machine da skill, rodado nos mesmos dados, chega ao mesmo quadro: expectativa de −0,033R "
      "por operação **antes** de custos. Os custos tiram cerca de 0,1R a mais de cada operação.")
    A("")
    A("Conclusão honesta: nestes 60 dias a estratégia, como vem configurada no pacote, **perdeu dinheiro depois "
      "de taxas e slippage** nos EUA e nas ações da B3. No WIN, com pouco capital, o tamanho do stop é "
      "incompatível com a conta. Isso é coerente com o estudo de Chague, De-Losso e Giovannetti (FGV/USP) "
      "sobre day traders no mercado futuro brasileiro.")
    A("")
    A("## 1. Instalação e modo simulado")
    A("")
    A("- O código do pacote (commit `3d0f4ef`, licença MIT) foi lido antes de rodar. Só usa a biblioteca padrão "
      "do Python e lê endpoints públicos (Yahoo, Nasdaq Trader, SEC, House Clerk). Não há nada que envie ordens: "
      "o `trader-broker` só monta o ticket, e o envio dependeria de um conector de corretora (Alpaca) que não "
      "está instalado aqui.")
    A("- A suíte de testes offline do pacote passou: 315 testes OK.")
    A("- Os comandos `/plugin marketplace add ...` e `/plugin install ...` são comandos interativos do Claude Code "
      "e não rodam nesta sessão na nuvem. Por isso as 11 pastas `trader-*` foram copiadas para "
      "`~/.claude/skills/`, a alternativa que o README do pacote indica. No seu computador, os dois comandos "
      "`/plugin` funcionam normalmente.")
    A("- `trader/config.json` usa `\"paper\": true`, orçamento de US$ 1.000, perda máxima de US$ 10 por operação e "
      "de US$ 30 por dia, no máximo 3 operações por dia, sem entradas antes de 09:45 nem depois de 15:30, e "
      "zeragem às 15:55.")
    A("- A cadeia completa rodou em um pregão passado (NVDA, 25/11/2026, relógio fixado em 10:00): entry "
      "(TRIGGERED a US$ 145,62) → exit (stop 143,11 no meio da faixa, alvo 150,64 = 2R) → timemachine (10.000 "
      "replays, seed 19: alvo primeiro 4,0 %, stop primeiro 49,4 %; veredito *Strongly toward the stop*) → "
      "budget (3 ações, perda máxima de US$ 7,53) → risk (PASS) → broker (ticket PAPER, *NOT READY* porque a "
      "checagem de risco não era do dia). Nada foi enviado.")
    A("")
    A("## 2. Regra testada (definida antes de rodar)")
    A("")
    A("São os padrões do pacote. Nenhum parâmetro foi otimizado.")
    A("")
    A("| item | regra |")
    A("|---|---|")
    A("| faixa de abertura | primeiros 15 min (EUA 09:30–09:45 ET; B3 10:00–10:15 BRT) |")
    A("| sinal | primeiro candle de 5 min que **fecha** acima da máxima da faixa (compra). Na variante WIN compra+venda, também vende no primeiro fechamento abaixo da mínima |")
    A("| stop | meio da faixa, arredondado para longe da entrada (padrão do trader-exit) |")
    A("| alvo | 2R (padrão do trader-exit). Também testado com 1R, o exemplo do Reel |")
    A("| quando são definidos | no fechamento do candle de sinal, **antes** da entrada, com base nesse preço |")
    A("| entrada | ordem a mercado na **abertura do candle seguinte** + slippage |")
    A("| gestão | candle a candle; se um candle toca stop e alvo, conta como stop. O alvo só é executado se o preço passar 1 tick além dele. Se houver gap através do stop, a saída é na abertura (pior que o stop) |")
    A("| horário | sem sinal depois de 15:30 (EUA) / 16:30 (B3). Zeragem às 15:55 (EUA) / 16:45 (B3, antes do call de fechamento) |")
    A("| limites (trader-risk) | 1 operação por ativo por dia; até 3 operações por dia na carteira, por ordem de horário; tamanho = o menor entre perda máx./risco, 75 % do capital e o caixa com 10 % de reserva; ações inteiras |")
    A("| dias excluídos | pregões incompletos (meio pregão de 27/11 nos EUA), como faz o timemachine |")
    A("")
    A("## 3. Custos e premissas")
    A("")
    A("Valores aproximados, não confirmados com corretora. Estão no topo de `backtest.py` e podem ser trocados.")
    A("")
    A("| mercado | corretagem | taxas | slippage por lado | stop |")
    A("|---|---|---|---|---|")
    A("| EUA (ex.: Alpaca) | US$ 0 | SEC US$ 27,80 por milhão vendido + FINRA TAF US$ 0,000195/ação | máx(US$ 0,01; 0,02 %) por ação | 2× o slippage |")
    A("| B3 fracionário | R$ 0 | ~0,023 % por lado (emolumentos + liquidação de day trade) | R$ 0,02 por ação (spread do fracionário) | R$ 0,03 por ação |")
    A("| WIN | R$ 0 | R$ 0,25 por contrato por lado (emolumentos + registro, varia por faixa) | 1 tick (5 pts = R$ 1) | 2 ticks |")
    A("")
    A("- **IR**: na B3 o day trade paga 20 % sobre o lucro líquido do mês (com 1 % de IRRF), e prejuízos podem ser "
      "compensados nos meses seguintes. O relatório mostra quanto seria devido em cada cenário. Ganhos no exterior "
      "seguem regras próprias (Lei 14.754/2023) e o câmbio tem custo; nada disso entrou no resultado dos EUA.")
    A("- **WIN**: o Yahoo não tem o contrato futuro. Usei o **Ibovespa à vista (^BVSP)** em pontos como proxy, a "
      "R$ 0,20 por ponto. O futuro abre às 9:00 e tem base (prêmio) em relação ao índice, então a faixa de "
      "abertura real do WIN é outra. Trate esses números como aproximação. A margem de day trade varia por "
      "corretora (algo como R$ 100 a R$ 300 por contrato).")
    A("- **Fracionário**: usei os preços do lote padrão (PETR4 etc.), mais um slippage maior. O livro do fracionário "
      "(PETR4F) é mais raso.")
    A("")
    A("## 4. Resultados (com taxas e slippage)")
    A("")
    A("### Alvo 2R (padrão do pacote)")
    A("")
    A(HEAD)
    A(main_row("EUA ações, US$ 1.000", "EUA_acoes_2R"))
    A(main_row("B3 fracionário, R$ 1.000", "B3_fracionario_2R"))
    A(main_row("WIN só compra, sem filtro", "WIN_compra_2R"))
    A(main_row("WIN compra+venda, sem filtro", "WIN_compra_venda_2R"))
    A(main_row("WIN só compra, filtro R$ 100", "WIN_compra_filtro_risco_2R"))
    A(main_row("WIN compra+venda, filtro R$ 100", "WIN_compra_venda_filtro_risco_2R"))
    A("")
    A("### Alvo 1R (exemplo do Reel)")
    A("")
    A(HEAD)
    A(main_row("EUA ações, US$ 1.000", "EUA_acoes_1R"))
    A(main_row("B3 fracionário, R$ 1.000", "B3_fracionario_1R"))
    A(main_row("WIN só compra, sem filtro", "WIN_compra_1R"))
    A(main_row("WIN compra+venda, sem filtro", "WIN_compra_venda_1R"))
    A(main_row("WIN só compra, filtro R$ 100", "WIN_compra_filtro_risco_1R"))
    A(main_row("WIN compra+venda, filtro R$ 100", "WIN_compra_venda_filtro_risco_1R"))
    A("")
    A("Como ler: \"acerto\" é a fração de operações com resultado líquido positivo. \"Expectativa R\" é o "
      "resultado médio por operação em múltiplos do risco planejado. O IC 95 % vem de bootstrap (5.000 "
      "reamostragens, seed 19): **quando o intervalo inclui zero, a amostra não distingue a estratégia do "
      "acaso**. O drawdown é medido operação a operação, do pico ao fundo da curva de resultado acumulado.")
    A("")
    A("**IR de day trade estimado (B3, 20 % sobre o lucro mensal, com compensação de prejuízo):**")
    A("")
    A("| cenário | líquido antes do IR | IR | líquido após IR |")
    A("|---|---:|---:|---:|")
    for k, lab in (("B3_fracionario_2R", "B3 fracionário 2R"), ("B3_fracionario_1R", "B3 fracionário 1R"),
                   ("WIN_compra_2R", "WIN só compra 2R"), ("WIN_compra_filtro_risco_2R", "WIN só compra, filtro, 2R"),
                   ("WIN_compra_filtro_risco_1R", "WIN só compra, filtro, 1R")):
        s = S[k]
        A("| %s | %s | %s | %s |" % (lab, money(s["liquido"], "R$"), money(-s["ir_daytrade_20pct"], "R$"),
                                     money(s["liquido_apos_ir"], "R$")))
    A("")
    A("O IR aparece mesmo com o período no prejuízo porque o prejuízo de um mês só abate o lucro dos meses "
      "*seguintes*. Um mês bom depois de um ruim não devolve o imposto já pago.")
    A("")
    A("## 5. WIN com pouco capital: o problema é o tamanho do stop")
    A("")
    A("Com o stop no meio da faixa de 15 min, a distância até o stop no Ibovespa variou de ~280 a ~11.300 pontos "
      "(R$ 55 a R$ 2.260 por contrato; o maior foi em 05/10, dia seguinte ao 1º turno da eleição). Com R$ 1.000 "
      "e o contrato mínimo de 1 WIN, não há como reduzir a posição. Uma única operação pode levar 20 % a 200 % da "
      "conta. Para aplicar a regra do trader-risk (perda no stop ≤ limite), testei vários limites:")
    A("")
    A(sens_table())
    A("")
    A("Cuidado ao ler esta tabela:")
    A("")
    A("- na variante só compra, todos os limites de R$ 60 a R$ 300 ficaram positivos com alvo 2R: neste período, as "
      "perdas grandes vieram dos dias de faixa muito larga (por isso a expectativa em R sem filtro é ~0, mas o "
      "resultado em reais é muito negativo). É uma **hipótese para testar em outro período**, não uma conclusão;")
    A("- o filtro deixa poucas operações (n de 2 a 38 em 60 pregões); com isso, um ou dois dias decidem o resultado;")
    A("- o limite de R$ 100 está entre os melhores da tabela, e foi definido depois de ver as perdas sem filtro. "
      "É o tipo de escolha que dá ótimo resultado no passado e não se repete;")
    A("- mesmo R$ 100 já é 10 % do capital por operação. Três stops seguidos levariam 30 % da conta;")
    A("- é um único período de 60 dias, com eleição no meio, e com dados do índice à vista em vez do futuro.")
    A("")
    A("Para um teste sério no WIN seriam necessários candles do próprio contrato futuro (por exemplo, exportados da "
      "plataforma da corretora, Profit ou MetaTrader), de vários meses ou anos, com a faixa de abertura às 9:00.")
    A("")
    A("## 6. Validação contra a própria skill")
    A("")
    A("`compare_skill.py` chama a função `history_replay` do trader-timemachine nos mesmos arquivos de dados, "
      "sem custos, com entrada no fechamento do sinal e sem limite diário. Resultado nos 9 papéis dos EUA: "
      "**312 sinais, −0,033R por operação (2R) e −0,070R (1R)**. O `backtest.py`, nas mesmas condições (sem custos "
      "e sem limite), dá 308 sinais e −0,037R (2R). Ou seja, o motor reproduz a skill. Com custos, a expectativa "
      "cai para −0,137R (2R) e −0,186R (1R). Por papel (2R, sem custos): SPY +0,29R, AAPL +0,16R, AMD +0,12R e QQQ "
      "+0,02R ficaram positivos; TSLA, NVDA, META, AMZN e MSFT, negativos. Isso varia de um período para outro e "
      "não indica preferência por nenhum papel.")
    A("")
    A("## 7. Limitações")
    A("")
    A("- 60 pregões é pouco: os intervalos de confiança são largos e um regime de mercado domina o resultado;")
    A("- candles de 5 min não mostram a ordem dos preços dentro do candle. A regra \"stop antes do alvo\" é "
      "conservadora, mas não é a execução real;")
    A("- dados gratuitos e não oficiais do Yahoo; a B3 tem candles faltando em alguns pregões;")
    A("- WIN simulado pelo índice à vista; fracionário simulado pelo lote padrão;")
    A("- taxas e slippage são estimativas. Confirme com a sua corretora e substitua em `backtest.py`;")
    A("- não houve teste fora da amostra: qualquer ajuste feito a partir destes números precisaria ser testado "
      "em outro período, de preferência à frente (paper trading ao vivo).")
    A("")
    A("## 8. Como repetir")
    A("")
    A("```bash")
    A("cd day-trade-backtest")
    A("python3 backtest.py        # usa data/*.json.gz -> results/*.csv e results/summary.json")
    A("python3 make_report.py     # -> RELATORIO.md")
    A("python3 compare_skill.py   # validação com a função da própria skill (precisa das skills em ~/.claude/skills)")
    A("python3 fetch_data.py SPY PETR4.SA ^BVSP   # baixa dados novos (substitui os de data/)")
    A("```")
    A("")
    A("Todas as operações de todos os cenários (incluindo 1R e sem custos) estão em `results/*.csv`.")
    A("")
    A("## Apêndice: cada entrada e saída (cenários principais, alvo 2R, com custos)")
    A("")
    A("Preços de entrada e saída já incluem o slippage. \"líquido\" desconta também as taxas. Horários: ET nos EUA e "
      "BRT na B3. \"sinal\" é o horário de início do candle que fechou fora da faixa.")
    A("")
    A("### A1. EUA ações (US$)")
    A("")
    A(trade_table("EUA_acoes_2R", "US$"))
    A("")
    A("### A2. B3 fracionário (R$)")
    A("")
    A(trade_table("B3_fracionario_2R", "R$"))
    A("")
    A("### A3. WIN só compra, sem filtro (preços em pontos, proxy ^BVSP; 1 contrato)")
    A("")
    A(trade_table("WIN_compra_2R", "R$", points=True))
    A("")
    A("### A4. WIN compra+venda, sem filtro (pontos; 1 contrato)")
    A("")
    A(trade_table("WIN_compra_venda_2R", "R$", points=True))
    A("")
    with open(os.path.join(HERE, "RELATORIO.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))
    print("RELATORIO.md escrito,", len(md), "linhas")


if __name__ == "__main__":
    main()
