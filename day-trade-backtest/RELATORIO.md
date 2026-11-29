# Backtest: rompimento da faixa de abertura (ORB) com a day-trader-skill

Estudo **simulado** (paper). Nenhuma ordem foi enviada. Não é recomendação de investimento.
Dados: Yahoo Finance, candles de 5 min dos últimos 60 pregões (EUA: 2026-09-03 a 2026-11-25; B3: 2026-09-01 a 2026-11-27), baixados em 29/11/2026 e guardados em `data/` para que tudo possa ser repetido.

## Resumo

- **Ações dos EUA** (9 papéis líquidos, US$ 1.000, risco de US$ 10 por operação, alvo 2R): 153 operações, acerto de 37,9 %, resultado líquido de **−US$ 164,85 (−16,5 %)**, pior dia −US$ 22,62, drawdown máximo −US$ 165,18.
- **B3, ações no fracionário** (6 papéis, R$ 1.000, risco de R$ 10 por operação, alvo 2R): 155 operações, acerto de 31,0 %, líquido de **−R$ 232,38 (−23,2 %)**, drawdown máximo −R$ 292,21. Aqui os custos pesam mais: sem eles o resultado seria −R$ 63,42.
- **Mini-índice WIN** (proxy: Ibovespa à vista, 1 contrato, R$ 1.000): a regra do pacote (stop no meio da faixa) arrisca de R$ 55 a R$ 2.260 por contrato. Sem filtro de risco: 42 operações, **−R$ 534,35**, drawdown de −R$ 1.865,19, ou seja, **186,5 % do capital: a conta quebraria** antes do fim do teste.
- Com o limite de perda do trader-risk (R$ 100 por operação) o WIN sobra com só **7 operações em 60 pregões** e resultado de +R$ 444,93. É uma amostra pequena demais para concluir algo, e o valor do limite foi escolhido depois de ver os dados (veja a tabela de sensibilidade).
- O próprio Time Machine da skill, rodado nos mesmos dados, chega ao mesmo quadro: expectativa de −0,033R por operação **antes** de custos. Os custos tiram cerca de 0,1R a mais de cada operação.

Conclusão honesta: nestes 60 dias a estratégia, como vem configurada no pacote, **perdeu dinheiro depois de taxas e slippage** nos EUA e nas ações da B3. No WIN, com pouco capital, o tamanho do stop é incompatível com a conta. Isso é coerente com o estudo de Chague, De-Losso e Giovannetti (FGV/USP) sobre day traders no mercado futuro brasileiro.

## 1. Instalação e modo simulado

- O código do pacote (commit `3d0f4ef`, licença MIT) foi lido antes de rodar. Só usa a biblioteca padrão do Python e lê endpoints públicos (Yahoo, Nasdaq Trader, SEC, House Clerk). Não há nada que envie ordens: o `trader-broker` só monta o ticket, e o envio dependeria de um conector de corretora (Alpaca) que não está instalado aqui.
- A suíte de testes offline do pacote passou: 315 testes OK.
- Os comandos `/plugin marketplace add ...` e `/plugin install ...` são comandos interativos do Claude Code e não rodam nesta sessão na nuvem. Por isso as 11 pastas `trader-*` foram copiadas para `~/.claude/skills/`, a alternativa que o README do pacote indica. No seu computador, os dois comandos `/plugin` funcionam normalmente.
- `trader/config.json` usa `"paper": true`, orçamento de US$ 1.000, perda máxima de US$ 10 por operação e de US$ 30 por dia, no máximo 3 operações por dia, sem entradas antes de 09:45 nem depois de 15:30, e zeragem às 15:55.
- A cadeia completa rodou em um pregão passado (NVDA, 25/11/2026, relógio fixado em 10:00): entry (TRIGGERED a US$ 145,62) → exit (stop 143,11 no meio da faixa, alvo 150,64 = 2R) → timemachine (10.000 replays, seed 19: alvo primeiro 4,0 %, stop primeiro 49,4 %; veredito *Strongly toward the stop*) → budget (3 ações, perda máxima de US$ 7,53) → risk (PASS) → broker (ticket PAPER, *NOT READY* porque a checagem de risco não era do dia). Nada foi enviado.

## 2. Regra testada (definida antes de rodar)

São os padrões do pacote. Nenhum parâmetro foi otimizado.

| item | regra |
|---|---|
| faixa de abertura | primeiros 15 min (EUA 09:30–09:45 ET; B3 10:00–10:15 BRT) |
| sinal | primeiro candle de 5 min que **fecha** acima da máxima da faixa (compra). Na variante WIN compra+venda, também vende no primeiro fechamento abaixo da mínima |
| stop | meio da faixa, arredondado para longe da entrada (padrão do trader-exit) |
| alvo | 2R (padrão do trader-exit). Também testado com 1R, o exemplo do Reel |
| quando são definidos | no fechamento do candle de sinal, **antes** da entrada, com base nesse preço |
| entrada | ordem a mercado na **abertura do candle seguinte** + slippage |
| gestão | candle a candle; se um candle toca stop e alvo, conta como stop. O alvo só é executado se o preço passar 1 tick além dele. Se houver gap através do stop, a saída é na abertura (pior que o stop) |
| horário | sem sinal depois de 15:30 (EUA) / 16:30 (B3). Zeragem às 15:55 (EUA) / 16:45 (B3, antes do call de fechamento) |
| limites (trader-risk) | 1 operação por ativo por dia; até 3 operações por dia na carteira, por ordem de horário; tamanho = o menor entre perda máx./risco, 75 % do capital e o caixa com 10 % de reserva; ações inteiras |
| dias excluídos | pregões incompletos (meio pregão de 27/11 nos EUA), como faz o timemachine |

## 3. Custos e premissas

Valores aproximados, não confirmados com corretora. Estão no topo de `backtest.py` e podem ser trocados.

| mercado | corretagem | taxas | slippage por lado | stop |
|---|---|---|---|---|
| EUA (ex.: Alpaca) | US$ 0 | SEC US$ 27,80 por milhão vendido + FINRA TAF US$ 0,000195/ação | máx(US$ 0,01; 0,02 %) por ação | 2× o slippage |
| B3 fracionário | R$ 0 | ~0,023 % por lado (emolumentos + liquidação de day trade) | R$ 0,02 por ação (spread do fracionário) | R$ 0,03 por ação |
| WIN | R$ 0 | R$ 0,25 por contrato por lado (emolumentos + registro, varia por faixa) | 1 tick (5 pts = R$ 1) | 2 ticks |

- **IR**: na B3 o day trade paga 20 % sobre o lucro líquido do mês (com 1 % de IRRF), e prejuízos podem ser compensados nos meses seguintes. O relatório mostra quanto seria devido em cada cenário. Ganhos no exterior seguem regras próprias (Lei 14.754/2023) e o câmbio tem custo; nada disso entrou no resultado dos EUA.
- **WIN**: o Yahoo não tem o contrato futuro. Usei o **Ibovespa à vista (^BVSP)** em pontos como proxy, a R$ 0,20 por ponto. O futuro abre às 9:00 e tem base (prêmio) em relação ao índice, então a faixa de abertura real do WIN é outra. Trate esses números como aproximação. A margem de day trade varia por corretora (algo como R$ 100 a R$ 300 por contrato).
- **Fracionário**: usei os preços do lote padrão (PETR4 etc.), mais um slippage maior. O livro do fracionário (PETR4F) é mais raso.

## 4. Resultados (com taxas e slippage)

### Alvo 2R (padrão do pacote)

| cenário | operações | acerto | bruto sem custos | slippage | taxas | líquido (% capital) | expectativa R/op [IC 95 %] | profit factor | pior dia | drawdown máx. (% capital) | maior seq. de perdas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EUA ações, US$ 1.000 | 153 | 37,9 % | −US$ 119,99 | −US$ 42,30 | −US$ 2,55 | **−US$ 164,85** (−16,5 %) | −0,142 [−0,33; 0,06] | 0,61 | −US$ 22,62 (2026-11-25) | −US$ 165,18 (−16,5 %) | 10 |
| B3 fracionário, R$ 1.000 | 155 | 31,0 % | −R$ 63,42 | −R$ 118,41 | −R$ 50,55 | **−R$ 232,38** (−23,2 %) | −0,387 [−0,59; −0,17] | 0,57 | −R$ 26,91 (2026-11-03) | −R$ 292,21 (−29,2 %) | 12 |
| WIN só compra, sem filtro | 42 | 40,5 % | −R$ 419,35 | −R$ 94,00 | −R$ 21,00 | **−R$ 534,35** (−53,4 %) | 0,017 [−0,35; 0,40] | 0,86 | −R$ 412,88 (2026-09-03) | −R$ 1.865,19 (−186,5 %) | 4 |
| WIN compra+venda, sem filtro | 55 | 34,5 % | −R$ 2.288,19 | −R$ 128,00 | −R$ 27,50 | **−R$ 2.443,69** (−244,4 %) | −0,122 [−0,44; 0,22] | 0,60 | −R$ 412,88 (2026-09-03) | −R$ 3.366,23 (−336,6 %) | 6 |
| WIN só compra, filtro R$ 100 | 7 | 57,1 % | +R$ 460,43 | −R$ 12,00 | −R$ 3,50 | **+R$ 444,93** (+44,5 %) | 0,840 [−0,11; 1,69] | 4,15 | −R$ 66,16 (2026-11-19) | −R$ 74,96 (−7,5 %) | 2 |
| WIN compra+venda, filtro R$ 100 | 8 | 62,5 % | +R$ 566,83 | −R$ 14,00 | −R$ 4,00 | **+R$ 548,83** (+54,9 %) | 0,880 [−0,22; 1,64] | 3,45 | −R$ 96,48 (2026-09-16) | −R$ 96,48 (−9,6 %) | 1 |

### Alvo 1R (exemplo do Reel)

| cenário | operações | acerto | bruto sem custos | slippage | taxas | líquido (% capital) | expectativa R/op [IC 95 %] | profit factor | pior dia | drawdown máx. (% capital) | maior seq. de perdas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EUA ações, US$ 1.000 | 153 | 44,4 % | −US$ 134,67 | −US$ 37,76 | −US$ 2,55 | **−US$ 174,98** (−17,5 %) | −0,177 [−0,33; −0,03] | 0,55 | −US$ 22,62 (2026-11-25) | −US$ 174,98 (−17,5 %) | 6 |
| B3 fracionário, R$ 1.000 | 155 | 49,0 % | −R$ 1,82 | −R$ 102,75 | −R$ 50,57 | **−R$ 155,14** (−15,5 %) | −0,254 [−0,42; −0,09] | 0,62 | −R$ 22,83 (2026-11-18) | −R$ 183,28 (−18,3 %) | 5 |
| WIN só compra, sem filtro | 42 | 50,0 % | −R$ 821,32 | −R$ 85,00 | −R$ 21,00 | **−R$ 927,32** (−92,7 %) | −0,054 [−0,33; 0,22] | 0,72 | −R$ 412,88 (2026-09-03) | −R$ 1.684,96 (−168,5 %) | 4 |
| WIN compra+venda, sem filtro | 55 | 43,6 % | −R$ 2.506,19 | −R$ 118,00 | −R$ 27,50 | **−R$ 2.651,69** (−265,2 %) | −0,174 [−0,41; 0,07] | 0,51 | −R$ 412,88 (2026-09-03) | −R$ 3.120,23 (−312,0 %) | 5 |
| WIN só compra, filtro R$ 100 | 7 | 85,7 % | +R$ 370,27 | −R$ 9,00 | −R$ 3,50 | **+R$ 357,77** (+35,8 %) | 0,700 [0,16; 1,00] | 6,61 | −R$ 63,82 (2026-09-16) | −R$ 63,82 (−6,4 %) | 1 |
| WIN compra+venda, filtro R$ 100 | 8 | 87,5 % | +R$ 503,83 | −R$ 10,00 | −R$ 4,00 | **+R$ 489,83** (+49,0 %) | 0,765 [0,29; 1,02] | 9,04 | −R$ 60,94 (2026-10-29) | −R$ 60,94 (−6,1 %) | 1 |

Como ler: "acerto" é a fração de operações com resultado líquido positivo. "Expectativa R" é o resultado médio por operação em múltiplos do risco planejado. O IC 95 % vem de bootstrap (5.000 reamostragens, seed 19): **quando o intervalo inclui zero, a amostra não distingue a estratégia do acaso**. O drawdown é medido operação a operação, do pico ao fundo da curva de resultado acumulado.

**IR de day trade estimado (B3, 20 % sobre o lucro mensal, com compensação de prejuízo):**

| cenário | líquido antes do IR | IR | líquido após IR |
|---|---:|---:|---:|
| B3 fracionário 2R | −R$ 232,38 | −R$ 7,49 | −R$ 239,88 |
| B3 fracionário 1R | −R$ 155,14 | −R$ 0,37 | −R$ 155,51 |
| WIN só compra 2R | −R$ 534,35 | −R$ 46,73 | −R$ 581,08 |
| WIN só compra, filtro, 2R | +R$ 444,93 | −R$ 88,99 | +R$ 355,95 |
| WIN só compra, filtro, 1R | +R$ 357,77 | −R$ 71,55 | +R$ 286,21 |

O IR aparece mesmo com o período no prejuízo porque o prejuízo de um mês só abate o lucro dos meses *seguintes*. Um mês bom depois de um ruim não devolve o imposto já pago.

## 5. WIN com pouco capital: o problema é o tamanho do stop

Com o stop no meio da faixa de 15 min, a distância até o stop no Ibovespa variou de ~280 a ~11.300 pontos (R$ 55 a R$ 2.260 por contrato; o maior foi em 05/10, dia seguinte ao 1º turno da eleição). Com R$ 1.000 e o contrato mínimo de 1 WIN, não há como reduzir a posição. Uma única operação pode levar 20 % a 200 % da conta. Para aplicar a regra do trader-risk (perda no stop ≤ limite), testei vários limites:

| limite de perda por operação (1 WIN) | só compra 2R | só compra 1R | compra+venda 2R | compra+venda 1R |
|---|---|---|---|---|
| R$ 60 | n=2, +R$ 227,13 | n=2, +R$ 115,13 | n=2, +R$ 227,13 | n=2, +R$ 115,13 |
| R$ 80 | n=5, +R$ 86,01 | n=5, +R$ 182,84 | n=4, +R$ 100,03 | n=4, +R$ 121,03 |
| R$ 100 | n=7, +R$ 444,93 | n=7, +R$ 357,77 | n=8, +R$ 548,83 | n=8, +R$ 489,83 |
| R$ 120 | n=14, +R$ 299,18 | n=14, +R$ 215,02 | n=16, −R$ 20,94 | n=16, +R$ 25,06 |
| R$ 150 | n=23, +R$ 529,08 | n=23, +R$ 355,32 | n=26, +R$ 154,07 | n=26, −R$ 28,93 |
| R$ 200 | n=31, +R$ 208,27 | n=31, −R$ 136,48 | n=38, +R$ 345,62 | n=38, −R$ 353,38 |
| R$ 300 | n=35, +R$ 109,95 | n=35, −R$ 283,01 | n=45, −R$ 838,38 | n=45, −R$ 1.046,38 |
| sem limite | n=42, −R$ 534,35 | n=42, −R$ 927,32 | n=55, −R$ 2.443,69 | n=55, −R$ 2.651,69 |

Cuidado ao ler esta tabela:

- na variante só compra, todos os limites de R$ 60 a R$ 300 ficaram positivos com alvo 2R: neste período, as perdas grandes vieram dos dias de faixa muito larga (por isso a expectativa em R sem filtro é ~0, mas o resultado em reais é muito negativo). É uma **hipótese para testar em outro período**, não uma conclusão;
- o filtro deixa poucas operações (n de 2 a 38 em 60 pregões); com isso, um ou dois dias decidem o resultado;
- o limite de R$ 100 está entre os melhores da tabela, e foi definido depois de ver as perdas sem filtro. É o tipo de escolha que dá ótimo resultado no passado e não se repete;
- mesmo R$ 100 já é 10 % do capital por operação. Três stops seguidos levariam 30 % da conta;
- é um único período de 60 dias, com eleição no meio, e com dados do índice à vista em vez do futuro.

Para um teste sério no WIN seriam necessários candles do próprio contrato futuro (por exemplo, exportados da plataforma da corretora, Profit ou MetaTrader), de vários meses ou anos, com a faixa de abertura às 9:00.

## 6. Validação contra a própria skill

`compare_skill.py` chama a função `history_replay` do trader-timemachine nos mesmos arquivos de dados, sem custos, com entrada no fechamento do sinal e sem limite diário. Resultado nos 9 papéis dos EUA: **312 sinais, −0,033R por operação (2R) e −0,070R (1R)**. O `backtest.py`, nas mesmas condições (sem custos e sem limite), dá 308 sinais e −0,037R (2R). Ou seja, o motor reproduz a skill. Com custos, a expectativa cai para −0,137R (2R) e −0,186R (1R). Por papel (2R, sem custos): SPY +0,29R, AAPL +0,16R, AMD +0,12R e QQQ +0,02R ficaram positivos; TSLA, NVDA, META, AMZN e MSFT, negativos. Isso varia de um período para outro e não indica preferência por nenhum papel.

## 7. Limitações

- 60 pregões é pouco: os intervalos de confiança são largos e um regime de mercado domina o resultado;
- candles de 5 min não mostram a ordem dos preços dentro do candle. A regra "stop antes do alvo" é conservadora, mas não é a execução real;
- dados gratuitos e não oficiais do Yahoo; a B3 tem candles faltando em alguns pregões;
- WIN simulado pelo índice à vista; fracionário simulado pelo lote padrão;
- taxas e slippage são estimativas. Confirme com a sua corretora e substitua em `backtest.py`;
- não houve teste fora da amostra: qualquer ajuste feito a partir destes números precisaria ser testado em outro período, de preferência à frente (paper trading ao vivo).

## 8. Como repetir

```bash
cd day-trade-backtest
python3 backtest.py        # usa data/*.json.gz -> results/*.csv e results/summary.json
python3 make_report.py     # -> RELATORIO.md
python3 compare_skill.py   # validação com a função da própria skill (precisa das skills em ~/.claude/skills)
python3 fetch_data.py SPY PETR4.SA ^BVSP   # baixa dados novos (substitui os de data/)
```

Todas as operações de todos os cenários (incluindo 1R e sem custos) estão em `results/*.csv`.

## Apêndice: cada entrada e saída (cenários principais, alvo 2R, com custos)

Preços de entrada e saída já incluem o slippage. "líquido" desconta também as taxas. Horários: ET nos EUA e BRT na B3. "sinal" é o horário de início do candle que fechou fora da faixa.

### A1. EUA ações (US$)

| # | data | ativo | lado | sinal | entrada | stop | alvo | saída | motivo | qtd | líquido | R líq. |
|---:|---|---|---|---|---|---:|---:|---|---|---:|---:|---:|
| 1 | 2026-09-03 | TSLA | compra | 09:45 | 09:50 @ 377,51 | 370,54 | 391,21 | 10:00 @ 370,39 | stop | 1 | −US$ 7,12 | −1,03 |
| 2 | 2026-09-03 | NVDA | compra | 09:45 | 09:50 @ 228,85 | 226,59 | 233,23 | 10:30 @ 226,50 | stop | 3 | −US$ 7,07 | −1,07 |
| 3 | 2026-09-03 | MSFT | compra | 09:55 | 10:00 @ 511,84 | 506,24 | 522,86 | 15:55 @ 510,88 | horário | 1 | −US$ 0,98 | −0,18 |
| 4 | 2026-09-04 | NVDA | compra | 09:45 | 09:50 @ 234,15 | 231,79 | 238,70 | 11:00 @ 231,70 | stop | 3 | −US$ 7,37 | −1,07 |
| 5 | 2026-09-04 | QQQ | compra | 09:50 | 09:55 @ 721,22 | 719,61 | 724,06 | 10:10 @ 719,32 | stop | 1 | −US$ 1,92 | −1,30 |
| 6 | 2026-09-04 | AMD | compra | 09:50 | 09:55 @ 468,68 | 463,23 | 479,71 | 15:55 @ 476,55 | horário | 1 | +US$ 7,86 | 1,43 |
| 7 | 2026-09-08 | TSLA | compra | 10:20 | 10:25 @ 364,02 | 359,20 | 373,47 | 15:55 @ 367,86 | horário | 2 | +US$ 7,65 | 0,80 |
| 8 | 2026-09-08 | AMD | compra | 10:20 | 10:25 @ 497,28 | 492,36 | 506,59 | 11:10 @ 506,59 | alvo | 1 | +US$ 9,30 | 1,96 |
| 9 | 2026-09-08 | AMZN | compra | 13:00 | 13:05 @ 257,96 | 256,31 | 261,17 | 14:45 @ 256,21 | stop | 2 | −US$ 3,52 | −1,09 |
| 10 | 2026-09-09 | AMD | compra | 09:45 | 09:50 @ 519,73 | 512,05 | 534,68 | 15:55 @ 520,23 | horário | 1 | +US$ 0,48 | 0,06 |
| 11 | 2026-09-09 | QQQ | compra | 09:50 | 09:55 @ 718,03 | 716,51 | 720,69 | 10:25 @ 716,22 | stop | 1 | −US$ 1,83 | −1,32 |
| 12 | 2026-09-09 | AAPL | compra | 09:50 | 09:55 @ 316,35 | 315,63 | 317,67 | 09:55 @ 317,67 | alvo | 2 | +US$ 2,62 | 1,92 |
| 13 | 2026-09-10 | TSLA | compra | 09:45 | 09:50 @ 366,44 | 361,53 | 375,86 | 15:55 @ 363,08 | horário | 2 | −US$ 6,75 | −0,71 |
| 14 | 2026-09-10 | AMZN | compra | 09:45 | 09:50 @ 252,05 | 250,71 | 254,50 | 15:55 @ 251,35 | horário | 2 | −US$ 1,42 | −0,56 |
| 15 | 2026-09-10 | MSFT | compra | 09:45 | 09:50 @ 490,91 | 487,85 | 496,69 | 15:55 @ 492,39 | horário | 1 | +US$ 1,47 | 0,50 |
| 16 | 2026-09-11 | AMD | compra | 09:45 | 09:50 @ 513,44 | 507,11 | 525,75 | 15:55 @ 515,65 | horário | 1 | +US$ 2,19 | 0,35 |
| 17 | 2026-09-11 | QQQ | compra | 09:55 | 10:00 @ 717,07 | 715,05 | 720,50 | 10:00 @ 714,76 | stop | 1 | −US$ 2,33 | −1,28 |
| 18 | 2026-09-11 | NVDA | compra | 09:55 | 10:00 @ 221,67 | 220,18 | 224,41 | 10:30 @ 220,09 | stop | 3 | −US$ 4,77 | −1,13 |
| 19 | 2026-09-14 | QQQ | compra | 09:45 | 09:50 @ 706,58 | 703,64 | 712,05 | 12:45 @ 712,05 | alvo | 1 | +US$ 5,45 | 1,95 |
| 20 | 2026-09-14 | MSFT | compra | 09:50 | 09:55 @ 500,67 | 497,57 | 506,62 | 12:40 @ 506,62 | alvo | 1 | +US$ 5,94 | 1,97 |
| 21 | 2026-09-14 | AAPL | compra | 10:05 | 10:10 @ 334,29 | 332,77 | 337,18 | 10:15 @ 332,64 | stop | 2 | −US$ 3,32 | −1,13 |
| 22 | 2026-09-15 | AMD | compra | 09:50 | 09:55 @ 510,42 | 502,43 | 526,18 | 11:10 @ 502,23 | stop | 1 | −US$ 8,20 | −1,04 |
| 23 | 2026-09-16 | QQQ | compra | 09:45 | 09:50 @ 709,91 | 708,23 | 712,86 | 14:30 @ 707,95 | stop | 1 | −US$ 1,99 | −1,29 |
| 24 | 2026-09-16 | TSLA | compra | 09:45 | 09:50 @ 360,05 | 357,19 | 365,61 | 14:55 @ 357,05 | stop | 2 | −US$ 6,02 | −1,07 |
| 25 | 2026-09-16 | NVDA | compra | 09:45 | 09:50 @ 214,69 | 213,83 | 216,35 | 11:45 @ 216,35 | alvo | 3 | +US$ 4,97 | 1,97 |
| 26 | 2026-09-17 | AMD | compra | 09:45 | 09:50 @ 535,11 | 531,34 | 542,61 | 10:55 @ 542,61 | alvo | 1 | +US$ 7,49 | 1,99 |
| 27 | 2026-09-17 | NVDA | compra | 09:55 | 10:00 @ 219,08 | 217,92 | 221,25 | 15:55 @ 219,56 | horário | 3 | +US$ 1,41 | 0,42 |
| 28 | 2026-09-17 | TSLA | compra | 10:05 | 10:10 @ 373,03 | 367,25 | 384,27 | 11:00 @ 367,10 | stop | 1 | −US$ 5,94 | −1,05 |
| 29 | 2026-09-18 | AMD | compra | 09:50 | 09:55 @ 551,11 | 547,00 | 559,18 | 10:30 @ 546,78 | stop | 1 | −US$ 4,34 | −1,07 |
| 30 | 2026-09-18 | NVDA | compra | 10:10 | 10:15 @ 220,69 | 219,05 | 223,78 | 10:40 @ 218,96 | stop | 3 | −US$ 5,21 | −1,10 |
| 31 | 2026-09-18 | AMZN | compra | 11:00 | 11:05 @ 255,11 | 253,25 | 258,76 | 11:20 @ 253,15 | stop | 2 | −US$ 3,94 | −1,07 |
| 32 | 2026-09-21 | QQQ | compra | 09:45 | 09:50 @ 731,37 | 729,30 | 735,06 | 10:30 @ 735,06 | alvo | 1 | +US$ 3,67 | 1,91 |
| 33 | 2026-09-21 | NVDA | compra | 09:45 | 09:50 @ 224,58 | 222,99 | 227,66 | 10:00 @ 222,90 | stop | 3 | −US$ 5,05 | −1,08 |
| 34 | 2026-09-21 | AAPL | compra | 09:45 | 09:50 @ 335,78 | 334,34 | 338,45 | 11:45 @ 338,45 | alvo | 2 | +US$ 5,33 | 1,94 |
| 35 | 2026-09-22 | AMZN | compra | 09:45 | 09:50 @ 258,55 | 256,13 | 263,21 | 11:00 @ 256,03 | stop | 2 | −US$ 5,06 | −1,07 |
| 36 | 2026-09-22 | QQQ | compra | 09:50 | 09:55 @ 745,45 | 742,97 | 750,01 | 15:55 @ 747,53 | horário | 1 | +US$ 2,06 | 0,88 |
| 37 | 2026-09-22 | AMD | compra | 09:55 | 10:00 @ 618,18 | 612,01 | 630,81 | 15:55 @ 622,86 | horário | 1 | +US$ 4,65 | 0,74 |
| 38 | 2026-09-23 | TSLA | compra | 09:55 | 10:00 @ 385,21 | 381,77 | 391,79 | 10:05 @ 381,62 | stop | 1 | −US$ 3,61 | −1,08 |
| 39 | 2026-09-24 | TSLA | compra | 09:55 | 10:00 @ 378,95 | 377,43 | 381,81 | 10:15 @ 377,28 | stop | 1 | −US$ 1,68 | −1,15 |
| 40 | 2026-09-24 | AAPL | compra | 09:55 | 10:00 @ 337,39 | 335,69 | 340,68 | 11:05 @ 335,56 | stop | 2 | −US$ 3,68 | −1,11 |
| 41 | 2026-09-24 | QQQ | compra | 10:25 | 10:30 @ 738,02 | 736,00 | 741,68 | 10:55 @ 735,71 | stop | 1 | −US$ 2,33 | −1,23 |
| 42 | 2026-09-25 | MSFT | compra | 09:45 | 09:50 @ 515,58 | 505,56 | 535,40 | 15:55 @ 516,07 | horário | 1 | +US$ 0,47 | 0,05 |
| 43 | 2026-09-25 | QQQ | compra | 09:50 | 09:55 @ 745,21 | 743,11 | 748,97 | 10:00 @ 742,81 | stop | 1 | −US$ 2,42 | −1,24 |
| 44 | 2026-09-25 | AAPL | compra | 10:35 | 10:40 @ 337,40 | 335,66 | 340,70 | 15:40 @ 340,70 | alvo | 2 | +US$ 6,59 | 1,96 |
| 45 | 2026-09-28 | MSFT | compra | 09:50 | 09:55 @ 507,51 | 504,35 | 513,66 | 15:55 @ 509,20 | horário | 1 | +US$ 1,67 | 0,54 |
| 46 | 2026-09-28 | AMZN | compra | 10:20 | 10:25 @ 247,13 | 245,79 | 249,77 | 15:10 @ 245,69 | stop | 3 | −US$ 4,33 | −1,09 |
| 47 | 2026-09-29 | AMD | compra | 09:50 | 09:55 @ 621,58 | 612,63 | 638,93 | 11:50 @ 612,38 | stop | 1 | −US$ 9,22 | −1,05 |
| 48 | 2026-09-29 | MSFT | compra | 10:30 | 10:35 @ 511,27 | 505,89 | 521,49 | 13:10 @ 505,69 | stop | 1 | −US$ 5,60 | −1,08 |
| 49 | 2026-09-29 | AMZN | compra | 12:45 | 12:50 @ 247,47 | 246,62 | 249,01 | 13:05 @ 246,52 | stop | 3 | −US$ 2,86 | −1,20 |
| 50 | 2026-09-30 | AAPL | compra | 09:45 | 09:50 @ 333,47 | 331,61 | 336,93 | 10:00 @ 336,93 | alvo | 2 | +US$ 6,91 | 1,95 |
| 51 | 2026-09-30 | AMZN | compra | 09:45 | 09:50 @ 247,64 | 246,79 | 249,21 | 10:00 @ 249,21 | alvo | 3 | +US$ 4,69 | 1,94 |
| 52 | 2026-09-30 | META | compra | 09:50 | 09:55 @ 732,54 | 726,43 | 743,75 | 10:15 @ 726,14 | stop | 1 | −US$ 6,42 | −1,11 |
| 53 | 2026-10-01 | NVDA | compra | 09:50 | 09:55 @ 231,70 | 229,86 | 235,20 | 10:00 @ 229,77 | stop | 3 | −US$ 5,80 | −1,09 |
| 54 | 2026-10-01 | TSLA | compra | 10:45 | 10:50 @ 358,71 | 356,86 | 362,26 | 11:05 @ 356,72 | stop | 2 | −US$ 4,01 | −1,11 |
| 55 | 2026-10-02 | TSLA | compra | 10:00 | 10:05 @ 371,44 | 365,37 | 383,28 | 15:55 @ 371,25 | horário | 1 | −US$ 0,21 | −0,04 |
| 56 | 2026-10-02 | AMD | compra | 10:00 | 10:05 @ 641,74 | 635,33 | 654,87 | 11:10 @ 635,08 | stop | 1 | −US$ 6,68 | −1,03 |
| 57 | 2026-10-02 | AAPL | compra | 10:05 | 10:10 @ 333,74 | 332,01 | 337,07 | 11:05 @ 331,88 | stop | 2 | −US$ 3,74 | −1,11 |
| 58 | 2026-10-05 | TSLA | compra | 09:45 | 09:50 @ 374,17 | 368,36 | 385,68 | 15:55 @ 378,81 | horário | 1 | +US$ 4,63 | 0,80 |
| 59 | 2026-10-05 | AMZN | compra | 09:50 | 09:55 @ 252,57 | 251,18 | 255,25 | 10:15 @ 251,08 | stop | 2 | −US$ 2,99 | −1,10 |
| 60 | 2026-10-05 | META | compra | 10:10 | 10:15 @ 740,72 | 733,92 | 755,06 | 15:55 @ 742,50 | horário | 1 | +US$ 1,76 | 0,25 |
| 61 | 2026-10-06 | MSFT | compra | 09:45 | 09:50 @ 532,59 | 530,41 | 536,62 | 14:35 @ 530,20 | stop | 1 | −US$ 2,40 | −1,16 |
| 62 | 2026-10-06 | AAPL | compra | 10:15 | 10:20 @ 334,02 | 332,72 | 336,42 | 10:55 @ 332,59 | stop | 2 | −US$ 2,88 | −1,17 |
| 63 | 2026-10-06 | AMZN | compra | 10:20 | 10:25 @ 253,96 | 252,34 | 257,06 | 15:55 @ 256,35 | horário | 2 | +US$ 4,76 | 1,52 |
| 64 | 2026-10-07 | NVDA | compra | 10:05 | 10:10 @ 239,07 | 237,98 | 241,11 | 10:20 @ 237,88 | stop | 3 | −US$ 3,58 | −1,15 |
| 65 | 2026-10-07 | AMZN | compra | 11:05 | 11:10 @ 255,90 | 254,29 | 258,96 | 12:15 @ 258,96 | alvo | 2 | +US$ 6,10 | 1,96 |
| 66 | 2026-10-07 | MSFT | compra | 14:25 | 14:30 @ 531,74 | 528,94 | 537,05 | 15:55 @ 530,37 | horário | 1 | −US$ 1,38 | −0,51 |
| 67 | 2026-10-08 | NVDA | compra | 10:05 | 10:10 @ 235,86 | 234,53 | 238,35 | 12:40 @ 234,44 | stop | 3 | −US$ 4,28 | −1,12 |
| 68 | 2026-10-08 | AMD | compra | 10:20 | 10:25 @ 640,52 | 636,00 | 649,47 | 10:45 @ 635,75 | stop | 1 | −US$ 4,80 | −1,07 |
| 69 | 2026-10-08 | AAPL | compra | 10:30 | 10:35 @ 337,99 | 336,77 | 340,12 | 12:15 @ 340,12 | alvo | 2 | +US$ 4,25 | 1,90 |
| 70 | 2026-10-09 | TSLA | compra | 09:45 | 09:50 @ 387,62 | 384,25 | 394,25 | 10:00 @ 384,10 | stop | 1 | −US$ 3,53 | −1,06 |
| 71 | 2026-10-09 | AMZN | compra | 10:05 | 10:10 @ 259,29 | 257,50 | 262,75 | 15:50 @ 262,75 | alvo | 2 | +US$ 6,91 | 1,97 |
| 72 | 2026-10-09 | MSFT | compra | 10:25 | 10:30 @ 531,81 | 528,92 | 537,29 | 15:55 @ 534,74 | horário | 1 | +US$ 2,92 | 1,05 |
| 73 | 2026-10-12 | META | compra | 11:05 | 11:10 @ 747,11 | 737,19 | 765,48 | 15:55 @ 742,63 | horário | 1 | −US$ 4,50 | −0,48 |
| 74 | 2026-10-12 | MSFT | compra | 11:50 | 11:55 @ 542,37 | 538,90 | 548,68 | 13:05 @ 538,68 | stop | 1 | −US$ 3,70 | −1,13 |
| 75 | 2026-10-13 | QQQ | compra | 09:45 | 09:50 @ 743,78 | 741,23 | 748,44 | 10:50 @ 740,93 | stop | 1 | −US$ 2,87 | −1,19 |
| 76 | 2026-10-13 | AMZN | compra | 09:45 | 09:50 @ 262,65 | 260,68 | 266,47 | 10:10 @ 260,58 | stop | 2 | −US$ 4,17 | −1,08 |
| 77 | 2026-10-13 | AMD | compra | 09:50 | 09:55 @ 588,64 | 579,03 | 607,43 | 15:55 @ 603,20 | horário | 1 | +US$ 14,54 | 1,54 |
| 78 | 2026-10-14 | QQQ | compra | 09:45 | 09:50 @ 740,34 | 738,16 | 744,22 | 09:50 @ 737,86 | stop | 1 | −US$ 2,49 | −1,23 |
| 79 | 2026-10-15 | AMZN | compra | 09:45 | 09:50 @ 250,78 | 249,67 | 253,07 | 09:50 @ 249,57 | stop | 2 | −US$ 2,43 | −1,08 |
| 80 | 2026-10-15 | META | compra | 09:55 | 10:00 @ 733,84 | 724,33 | 752,85 | 15:55 @ 737,11 | horário | 1 | +US$ 3,26 | 0,34 |
| 81 | 2026-10-15 | NVDA | compra | 10:15 | 10:20 @ 216,01 | 214,54 | 218,86 | 15:55 @ 217,51 | horário | 3 | +US$ 4,46 | 1,03 |
| 82 | 2026-10-16 | NVDA | compra | 10:15 | 10:20 @ 216,89 | 215,93 | 218,96 | 13:00 @ 215,84 | stop | 3 | −US$ 3,17 | −1,05 |
| 83 | 2026-10-19 | AAPL | compra | 10:00 | 10:05 @ 345,57 | 342,43 | 351,68 | 11:20 @ 342,29 | stop | 2 | −US$ 6,57 | −1,07 |
| 84 | 2026-10-19 | AMZN | compra | 10:05 | 10:10 @ 258,25 | 256,48 | 261,67 | 10:50 @ 261,67 | alvo | 2 | +US$ 6,82 | 1,97 |
| 85 | 2026-10-19 | QQQ | compra | 10:10 | 10:15 @ 720,40 | 719,19 | 722,43 | 11:05 @ 722,43 | alvo | 1 | +US$ 2,01 | 1,86 |
| 86 | 2026-10-20 | QQQ | compra | 09:55 | 10:00 @ 716,18 | 713,10 | 722,02 | 10:25 @ 722,02 | alvo | 1 | +US$ 5,82 | 1,96 |
| 87 | 2026-10-20 | TSLA | compra | 09:55 | 10:00 @ 370,69 | 367,06 | 377,64 | 15:55 @ 373,87 | horário | 2 | +US$ 6,34 | 0,90 |
| 88 | 2026-10-20 | AMD | compra | 10:00 | 10:05 @ 535,73 | 529,94 | 546,95 | 10:25 @ 546,95 | alvo | 1 | +US$ 11,21 | 1,98 |
| 89 | 2026-10-21 | TSLA | compra | 09:45 | 09:50 @ 387,63 | 383,59 | 395,49 | 10:35 @ 383,44 | stop | 1 | −US$ 4,21 | −1,06 |
| 90 | 2026-10-21 | META | compra | 09:45 | 09:50 @ 709,08 | 699,45 | 728,10 | 15:15 @ 699,17 | stop | 1 | −US$ 9,93 | −1,04 |
| 91 | 2026-10-21 | QQQ | compra | 10:45 | 10:50 @ 723,38 | 721,39 | 726,97 | 12:35 @ 726,97 | alvo | 1 | +US$ 3,57 | 1,92 |
| 92 | 2026-10-22 | TSLA | compra | 09:45 | 09:50 @ 383,31 | 377,92 | 394,27 | 13:05 @ 377,77 | stop | 1 | −US$ 5,55 | −1,02 |
| 93 | 2026-10-22 | AMD | compra | 09:50 | 09:55 @ 527,05 | 523,04 | 535,27 | 10:05 @ 522,83 | stop | 1 | −US$ 4,23 | −1,04 |
| 94 | 2026-10-23 | QQQ | compra | 09:45 | 09:50 @ 704,70 | 702,82 | 708,14 | 10:45 @ 708,14 | alvo | 1 | +US$ 3,42 | 1,93 |
| 95 | 2026-10-23 | META | compra | 09:45 | 09:50 @ 644,20 | 638,04 | 656,10 | 15:55 @ 642,41 | horário | 1 | −US$ 1,81 | −0,30 |
| 96 | 2026-10-23 | NVDA | compra | 09:55 | 10:00 @ 213,00 | 211,38 | 216,26 | 15:40 @ 211,30 | stop | 3 | −US$ 5,12 | −1,05 |
| 97 | 2026-10-26 | TSLA | compra | 09:50 | 09:55 @ 393,89 | 388,79 | 403,89 | 15:55 @ 390,49 | horário | 1 | −US$ 3,41 | −0,68 |
| 98 | 2026-10-26 | QQQ | compra | 10:15 | 10:20 @ 710,67 | 707,57 | 716,43 | 15:55 @ 712,09 | horário | 1 | +US$ 1,40 | 0,47 |
| 99 | 2026-10-26 | AMZN | compra | 10:15 | 10:20 @ 250,60 | 248,86 | 253,86 | 11:50 @ 248,76 | stop | 2 | −US$ 3,68 | −1,11 |
| 100 | 2026-10-27 | AAPL | compra | 10:30 | 10:35 @ 345,60 | 343,94 | 348,79 | 15:55 @ 346,47 | horário | 2 | +US$ 1,71 | 0,53 |
| 101 | 2026-10-27 | AMZN | compra | 10:45 | 10:50 @ 251,35 | 250,50 | 252,91 | 12:05 @ 252,91 | alvo | 2 | +US$ 3,12 | 1,95 |
| 102 | 2026-10-27 | QQQ | compra | 10:50 | 10:55 @ 718,71 | 716,39 | 722,15 | 12:00 @ 722,15 | alvo | 1 | +US$ 3,42 | 1,78 |
| 103 | 2026-10-28 | AMD | compra | 14:35 | 14:40 @ 574,46 | 569,74 | 583,93 | 15:55 @ 577,03 | horário | 1 | +US$ 2,56 | 0,54 |
| 104 | 2026-10-29 | META | compra | 09:55 | 10:00 @ 623,22 | 619,50 | 630,24 | 11:30 @ 630,24 | alvo | 1 | +US$ 7,00 | 1,95 |
| 105 | 2026-10-29 | TSLA | compra | 10:30 | 10:35 @ 406,60 | 403,46 | 412,51 | 15:35 @ 403,30 | stop | 1 | −US$ 3,31 | −1,10 |
| 106 | 2026-10-29 | AMD | compra | 11:10 | 11:15 @ 573,42 | 566,65 | 586,62 | 13:10 @ 566,42 | stop | 1 | −US$ 7,01 | −1,05 |
| 107 | 2026-10-30 | AMZN | compra | 09:45 | 09:50 @ 239,16 | 233,88 | 249,89 | 15:55 @ 240,45 | horário | 1 | +US$ 1,29 | 0,24 |
| 108 | 2026-10-30 | TSLA | compra | 09:50 | 09:55 @ 394,23 | 390,48 | 401,40 | 10:40 @ 401,40 | alvo | 1 | +US$ 7,16 | 1,97 |
| 109 | 2026-10-30 | QQQ | compra | 09:55 | 10:00 @ 698,47 | 695,72 | 703,10 | 10:10 @ 695,44 | stop | 1 | −US$ 3,05 | −1,24 |
| 110 | 2026-11-02 | AMZN | compra | 09:45 | 09:50 @ 250,56 | 246,33 | 258,89 | 15:30 @ 246,23 | stop | 2 | −US$ 8,67 | −1,04 |
| 111 | 2026-11-02 | META | compra | 10:00 | 10:05 @ 619,81 | 614,66 | 629,61 | 10:55 @ 614,41 | stop | 1 | −US$ 5,42 | −1,09 |
| 112 | 2026-11-02 | QQQ | compra | 10:10 | 10:15 @ 696,65 | 694,63 | 700,24 | 11:10 @ 694,35 | stop | 1 | −US$ 2,32 | −1,24 |
| 113 | 2026-11-03 | AAPL | compra | 09:45 | 09:50 @ 333,86 | 329,00 | 343,47 | 10:30 @ 328,87 | stop | 2 | −US$ 10,01 | −1,04 |
| 114 | 2026-11-03 | META | compra | 10:00 | 10:05 @ 615,57 | 612,61 | 620,71 | 10:55 @ 620,71 | alvo | 1 | +US$ 5,12 | 1,90 |
| 115 | 2026-11-03 | MSFT | compra | 10:05 | 10:10 @ 512,65 | 510,22 | 517,45 | 12:30 @ 517,45 | alvo | 1 | +US$ 4,78 | 1,98 |
| 116 | 2026-11-04 | QQQ | compra | 09:45 | 09:50 @ 698,06 | 692,76 | 708,23 | 10:50 @ 692,48 | stop | 1 | −US$ 5,60 | −1,09 |
| 117 | 2026-11-04 | TSLA | compra | 09:50 | 09:55 @ 384,17 | 379,28 | 393,86 | 15:55 @ 385,15 | horário | 1 | +US$ 0,98 | 0,20 |
| 118 | 2026-11-04 | AAPL | compra | 09:50 | 09:55 @ 351,02 | 345,73 | 361,26 | 15:55 @ 349,84 | horário | 1 | −US$ 1,19 | −0,23 |
| 119 | 2026-11-06 | SPY | compra | 09:45 | 09:50 @ 740,74 | 736,78 | 748,09 | 12:35 @ 736,49 | stop | 1 | −US$ 4,27 | −1,13 |
| 120 | 2026-11-06 | QQQ | compra | 09:45 | 09:50 @ 662,81 | 658,44 | 671,09 | 10:25 @ 658,18 | stop | 1 | −US$ 4,65 | −1,10 |
| 121 | 2026-11-06 | AAPL | compra | 09:50 | 09:55 @ 343,40 | 339,99 | 349,91 | 15:55 @ 342,79 | horário | 2 | −US$ 1,24 | −0,19 |
| 122 | 2026-11-09 | SPY | compra | 09:45 | 09:50 @ 747,19 | 743,91 | 753,38 | 14:35 @ 753,38 | alvo | 1 | +US$ 6,17 | 1,96 |
| 123 | 2026-11-09 | QQQ | compra | 09:45 | 09:50 @ 672,05 | 666,33 | 683,32 | 15:55 @ 679,09 | horário | 1 | +US$ 7,03 | 1,24 |
| 124 | 2026-11-09 | NVDA | compra | 09:45 | 09:50 @ 177,44 | 173,84 | 184,64 | 15:55 @ 177,93 | horário | 2 | +US$ 0,99 | 0,14 |
| 125 | 2026-11-10 | QQQ | compra | 09:50 | 09:55 @ 675,93 | 672,69 | 682,15 | 10:50 @ 672,42 | stop | 1 | −US$ 3,52 | −1,12 |
| 126 | 2026-11-10 | META | compra | 09:55 | 10:00 @ 643,51 | 639,29 | 652,32 | 11:45 @ 639,03 | stop | 1 | −US$ 4,49 | −1,03 |
| 127 | 2026-11-10 | AMZN | compra | 10:00 | 10:05 @ 272,45 | 269,05 | 279,09 | 11:15 @ 268,94 | stop | 2 | −US$ 7,04 | −1,05 |
| 128 | 2026-11-11 | AAPL | compra | 09:45 | 09:50 @ 353,75 | 351,37 | 358,31 | 15:55 @ 355,33 | horário | 2 | +US$ 3,15 | 0,68 |
| 129 | 2026-11-11 | TSLA | compra | 10:10 | 10:15 @ 393,22 | 389,51 | 400,22 | 15:50 @ 389,35 | stop | 1 | −US$ 3,88 | −1,09 |
| 130 | 2026-11-11 | QQQ | compra | 10:40 | 10:45 @ 689,22 | 686,96 | 693,44 | 11:55 @ 693,44 | alvo | 1 | +US$ 4,20 | 1,94 |
| 131 | 2026-11-12 | AMZN | compra | 09:50 | 09:55 @ 273,30 | 270,15 | 279,49 | 10:15 @ 270,04 | stop | 2 | −US$ 6,54 | −1,05 |
| 132 | 2026-11-12 | NVDA | compra | 09:55 | 10:00 @ 162,71 | 155,80 | 176,39 | 15:55 @ 165,42 | horário | 1 | +US$ 2,70 | 0,39 |
| 133 | 2026-11-12 | MSFT | compra | 09:55 | 10:00 @ 525,66 | 523,17 | 531,31 | 13:45 @ 522,96 | stop | 1 | −US$ 2,71 | −1,00 |
| 134 | 2026-11-13 | MSFT | compra | 09:45 | 09:50 @ 523,42 | 517,36 | 535,17 | 15:55 @ 525,44 | horário | 1 | +US$ 2,01 | 0,34 |
| 135 | 2026-11-13 | META | compra | 09:50 | 09:55 @ 635,80 | 629,97 | 647,09 | 10:10 @ 629,72 | stop | 1 | −US$ 6,10 | −1,07 |
| 136 | 2026-11-17 | AAPL | compra | 09:50 | 09:55 @ 354,75 | 352,67 | 358,70 | 10:40 @ 352,53 | stop | 2 | −US$ 4,46 | −1,11 |
| 137 | 2026-11-17 | AMZN | compra | 09:55 | 10:00 @ 259,33 | 258,16 | 261,47 | 10:30 @ 258,06 | stop | 2 | −US$ 2,56 | −1,17 |
| 138 | 2026-11-18 | AMZN | compra | 09:55 | 10:00 @ 263,33 | 261,36 | 267,12 | 13:20 @ 267,12 | alvo | 2 | +US$ 7,56 | 1,97 |
| 139 | 2026-11-18 | MSFT | compra | 13:35 | 13:40 @ 509,71 | 505,28 | 518,46 | 15:55 @ 508,01 | horário | 1 | −US$ 1,71 | −0,39 |
| 140 | 2026-11-19 | AMD | compra | 09:45 | 09:50 @ 554,61 | 544,54 | 574,35 | 09:55 @ 544,32 | stop | 1 | −US$ 10,30 | −1,04 |
| 141 | 2026-11-19 | MSFT | compra | 09:45 | 09:50 @ 525,47 | 521,60 | 532,85 | 10:10 @ 521,39 | stop | 1 | −US$ 4,09 | −1,09 |
| 142 | 2026-11-20 | MSFT | compra | 09:45 | 09:50 @ 499,13 | 494,61 | 508,39 | 10:35 @ 494,41 | stop | 1 | −US$ 4,73 | −1,03 |
| 143 | 2026-11-20 | SPY | compra | 09:50 | 09:55 @ 715,53 | 712,93 | 720,04 | 10:15 @ 712,64 | stop | 1 | −US$ 2,91 | −1,23 |
| 144 | 2026-11-20 | QQQ | compra | 09:50 | 09:55 @ 639,91 | 636,33 | 646,91 | 10:15 @ 636,08 | stop | 1 | −US$ 3,85 | −1,09 |
| 145 | 2026-11-23 | NVDA | compra | 09:55 | 10:00 @ 168,58 | 162,04 | 181,59 | 15:55 @ 164,43 | horário | 1 | −US$ 4,16 | −0,64 |
| 146 | 2026-11-23 | TSLA | compra | 10:10 | 10:15 @ 390,37 | 380,94 | 408,47 | 15:55 @ 385,30 | horário | 1 | −US$ 5,08 | −0,55 |
| 147 | 2026-11-23 | SPY | compra | 10:20 | 10:25 @ 727,22 | 719,16 | 740,65 | 11:40 @ 718,87 | stop | 1 | −US$ 8,36 | −1,17 |
| 148 | 2026-11-24 | SPY | compra | 09:45 | 09:50 @ 718,19 | 714,99 | 724,17 | 10:25 @ 714,70 | stop | 1 | −US$ 3,50 | −1,15 |
| 149 | 2026-11-24 | AAPL | compra | 09:45 | 09:50 @ 352,96 | 349,19 | 360,48 | 15:55 @ 353,49 | horário | 2 | +US$ 1,05 | 0,14 |
| 150 | 2026-11-24 | AMZN | compra | 09:45 | 09:50 @ 253,91 | 252,00 | 257,61 | 11:00 @ 251,90 | stop | 2 | −US$ 4,04 | −1,08 |
| 151 | 2026-11-25 | QQQ | compra | 09:55 | 10:00 @ 618,18 | 613,13 | 628,45 | 10:15 @ 612,88 | stop | 1 | −US$ 5,32 | −1,04 |
| 152 | 2026-11-25 | NVDA | compra | 09:55 | 10:00 @ 145,67 | 143,11 | 150,66 | 10:25 @ 143,05 | stop | 3 | −US$ 7,86 | −1,04 |
| 153 | 2026-11-25 | AMD | compra | 09:55 | 10:00 @ 387,60 | 378,32 | 405,95 | 10:10 @ 378,17 | stop | 1 | −US$ 9,44 | −1,02 |

### A2. B3 fracionário (R$)

| # | data | ativo | lado | sinal | entrada | stop | alvo | saída | motivo | qtd | líquido | R líq. |
|---:|---|---|---|---|---|---:|---:|---|---|---:|---:|---:|
| 1 | 2026-09-01 | PETR4 | compra | 10:30 | 10:35 @ 46,08 | 45,70 | 46,79 | 14:30 @ 46,79 | alvo | 16 | +R$ 11,02 | 1,91 |
| 2 | 2026-09-01 | BOVA11 | compra | 10:30 | 10:35 @ 175,87 | 175,46 | 176,78 | 10:55 @ 176,78 | alvo | 4 | +R$ 3,32 | 1,88 |
| 3 | 2026-09-01 | VALE3 | compra | 10:35 | 10:40 @ 78,32 | 77,71 | 79,63 | 16:45 @ 78,10 | horário | 9 | −R$ 2,30 | −0,40 |
| 4 | 2026-09-02 | VALE3 | compra | 10:15 | 10:20 @ 78,92 | 78,74 | 79,35 | 10:20 @ 79,35 | alvo | 9 | +R$ 3,54 | 1,97 |
| 5 | 2026-09-02 | BOVA11 | compra | 10:20 | 10:25 @ 178,45 | 177,88 | 179,48 | 10:30 @ 179,48 | alvo | 4 | +R$ 3,79 | 1,79 |
| 6 | 2026-09-02 | ITUB4 | compra | 10:25 | 10:30 @ 40,43 | 40,15 | 40,93 | 10:50 @ 40,93 | alvo | 18 | +R$ 8,66 | 1,85 |
| 7 | 2026-09-03 | ITUB4 | compra | 10:15 | 10:20 @ 42,21 | 41,97 | 42,63 | 11:30 @ 41,94 | stop | 17 | −R$ 4,92 | −1,32 |
| 8 | 2026-09-03 | BBAS3 | compra | 10:15 | 10:20 @ 22,81 | 22,65 | 23,08 | 11:10 @ 22,62 | stop | 32 | −R$ 6,41 | −1,43 |
| 9 | 2026-09-03 | PETR4 | compra | 10:20 | 10:25 @ 49,17 | 48,69 | 50,17 | 11:10 @ 48,66 | stop | 15 | −R$ 7,99 | −1,09 |
| 10 | 2026-09-04 | VALE3 | compra | 10:45 | 10:50 @ 78,55 | 78,23 | 79,17 | 10:50 @ 78,20 | stop | 9 | −R$ 3,47 | −1,25 |
| 11 | 2026-09-04 | BBDC4 | compra | 11:10 | 11:15 @ 17,81 | 17,72 | 17,91 | 12:25 @ 17,91 | alvo | 42 | +R$ 3,85 | 1,53 |
| 12 | 2026-09-04 | BOVA11 | compra | 11:10 | 11:15 @ 181,95 | 181,42 | 182,95 | 12:00 @ 182,95 | alvo | 4 | +R$ 3,66 | 1,80 |
| 13 | 2026-09-08 | VALE3 | compra | 10:15 | 10:20 @ 80,29 | 79,87 | 81,10 | 10:30 @ 79,84 | stop | 9 | −R$ 4,38 | −1,19 |
| 14 | 2026-09-08 | ITUB4 | compra | 10:15 | 10:20 @ 42,91 | 42,69 | 43,35 | 10:25 @ 42,66 | stop | 17 | −R$ 4,58 | −1,23 |
| 15 | 2026-09-08 | BOVA11 | compra | 10:15 | 10:20 @ 185,43 | 185,05 | 186,14 | 10:25 @ 185,02 | stop | 4 | −R$ 1,98 | −1,38 |
| 16 | 2026-09-09 | VALE3 | compra | 10:30 | 10:35 @ 79,35 | 78,70 | 80,51 | 11:20 @ 78,67 | stop | 9 | −R$ 6,45 | −1,19 |
| 17 | 2026-09-09 | BOVA11 | compra | 10:45 | 10:50 @ 183,97 | 183,69 | 184,51 | 10:50 @ 183,66 | stop | 4 | −R$ 1,58 | −1,46 |
| 18 | 2026-09-10 | BBDC4 | compra | 10:15 | 10:20 @ 17,81 | 17,71 | 17,96 | 10:25 @ 17,68 | stop | 42 | −R$ 5,80 | −1,73 |
| 19 | 2026-09-10 | BBAS3 | compra | 10:15 | 10:20 @ 22,23 | 22,02 | 22,57 | 11:20 @ 22,57 | alvo | 33 | +R$ 10,88 | 1,83 |
| 20 | 2026-09-10 | PETR4 | compra | 10:20 | 10:25 @ 49,22 | 49,04 | 49,55 | 10:30 @ 49,01 | stop | 15 | −R$ 3,49 | −1,37 |
| 21 | 2026-09-11 | PETR4 | compra | 11:50 | 11:55 @ 48,67 | 48,42 | 49,14 | 16:45 @ 48,88 | horário | 15 | +R$ 2,81 | 0,78 |
| 22 | 2026-09-14 | BOVA11 | compra | 10:15 | 10:20 @ 182,16 | 181,08 | 184,48 | 10:30 @ 181,05 | stop | 4 | −R$ 4,77 | −1,06 |
| 23 | 2026-09-15 | PETR4 | compra | 10:30 | 10:35 @ 49,53 | 49,18 | 50,17 | 12:00 @ 50,17 | alvo | 15 | +R$ 9,26 | 1,87 |
| 24 | 2026-09-15 | BOVA11 | compra | 12:15 | 12:20 @ 183,67 | 183,07 | 184,81 | 16:45 @ 183,87 | horário | 4 | +R$ 0,46 | 0,20 |
| 25 | 2026-09-15 | ITUB4 | compra | 13:50 | 13:55 @ 42,76 | 42,51 | 43,17 | 16:45 @ 42,71 | horário | 17 | −R$ 1,18 | −0,32 |
| 26 | 2026-09-16 | BBAS3 | compra | 11:25 | 11:30 @ 22,06 | 21,82 | 22,43 | 15:00 @ 22,43 | alvo | 34 | +R$ 12,23 | 1,80 |
| 27 | 2026-09-16 | BOVA11 | compra | 12:35 | 12:40 @ 183,64 | 183,31 | 184,13 | 12:50 @ 183,28 | stop | 4 | −R$ 1,78 | −1,65 |
| 28 | 2026-09-17 | PETR4 | compra | 10:15 | 10:20 @ 48,34 | 48,10 | 48,76 | 10:30 @ 48,07 | stop | 15 | −R$ 4,38 | −1,33 |
| 29 | 2026-09-17 | VALE3 | compra | 11:00 | 11:05 @ 73,96 | 73,61 | 74,61 | 13:00 @ 74,61 | alvo | 10 | +R$ 6,16 | 1,87 |
| 30 | 2026-09-17 | ITUB4 | compra | 12:15 | 12:20 @ 42,96 | 42,77 | 43,28 | 15:35 @ 42,74 | stop | 17 | −R$ 4,08 | −1,41 |
| 31 | 2026-09-18 | BBAS3 | compra | 10:15 | 10:20 @ 22,66 | 22,46 | 23,03 | 12:45 @ 23,03 | alvo | 33 | +R$ 11,86 | 1,89 |
| 32 | 2026-09-18 | PETR4 | compra | 10:40 | 10:45 @ 48,68 | 48,43 | 49,12 | 11:20 @ 48,40 | stop | 15 | −R$ 4,53 | −1,31 |
| 33 | 2026-09-21 | ITUB4 | compra | 10:30 | 10:35 @ 43,04 | 42,84 | 43,41 | 10:50 @ 42,81 | stop | 17 | −R$ 4,25 | −1,31 |
| 34 | 2026-09-21 | BOVA11 | compra | 10:30 | 10:35 @ 183,84 | 183,45 | 184,57 | 10:35 @ 183,42 | stop | 4 | −R$ 2,02 | −1,36 |
| 35 | 2026-09-21 | PETR4 | compra | 11:40 | 11:45 @ 48,35 | 48,15 | 48,70 | 12:25 @ 48,12 | stop | 15 | −R$ 3,78 | −1,40 |
| 36 | 2026-09-22 | BBDC4 | compra | 10:30 | 10:35 @ 18,09 | 17,98 | 18,25 | 14:50 @ 18,25 | alvo | 41 | +R$ 6,22 | 1,68 |
| 37 | 2026-09-22 | BOVA11 | compra | 10:30 | 10:35 @ 182,67 | 182,26 | 183,43 | 11:35 @ 182,23 | stop | 4 | −R$ 2,10 | −1,34 |
| 38 | 2026-09-22 | BBAS3 | compra | 10:35 | 10:40 @ 22,89 | 22,71 | 23,20 | 10:45 @ 22,68 | stop | 32 | −R$ 7,06 | −1,38 |
| 39 | 2026-09-23 | VALE3 | compra | 10:15 | 10:20 @ 72,35 | 72,15 | 72,70 | 10:35 @ 72,12 | stop | 10 | −R$ 2,63 | −1,46 |
| 40 | 2026-09-23 | ITUB4 | compra | 10:15 | 10:20 @ 43,02 | 42,80 | 43,34 | 10:25 @ 43,34 | alvo | 17 | +R$ 5,10 | 1,67 |
| 41 | 2026-09-23 | BBDC4 | compra | 10:15 | 10:20 @ 18,40 | 18,25 | 18,64 | 10:30 @ 18,64 | alvo | 40 | +R$ 9,26 | 1,78 |
| 42 | 2026-09-24 | BOVA11 | compra | 10:15 | 10:20 @ 182,91 | 182,56 | 183,55 | 10:20 @ 182,53 | stop | 4 | −R$ 1,86 | −1,41 |
| 43 | 2026-09-24 | PETR4 | compra | 11:10 | 11:15 @ 50,07 | 49,82 | 50,55 | 13:00 @ 49,79 | stop | 14 | −R$ 4,24 | −1,26 |
| 44 | 2026-09-25 | ITUB4 | compra | 11:20 | 11:25 @ 42,11 | 41,94 | 42,40 | 13:00 @ 42,40 | alvo | 17 | +R$ 4,60 | 1,80 |
| 45 | 2026-09-25 | BBDC4 | compra | 12:25 | 12:30 @ 17,89 | 17,78 | 18,06 | 16:45 @ 17,89 | horário | 41 | −R$ 0,34 | −0,09 |
| 46 | 2026-09-25 | VALE3 | compra | 13:00 | 13:05 @ 70,98 | 70,66 | 71,56 | 14:25 @ 70,63 | stop | 10 | −R$ 3,83 | −1,28 |
| 47 | 2026-09-28 | PETR4 | compra | 10:25 | 10:30 @ 48,71 | 48,44 | 49,19 | 11:55 @ 49,19 | alvo | 15 | +R$ 6,86 | 1,83 |
| 48 | 2026-09-28 | BBAS3 | compra | 10:30 | 10:35 @ 21,53 | 21,30 | 21,94 | 16:45 @ 21,47 | horário | 34 | −R$ 2,38 | −0,33 |
| 49 | 2026-09-28 | BOVA11 | compra | 10:30 | 10:35 @ 179,90 | 179,47 | 180,71 | 10:40 @ 179,44 | stop | 4 | −R$ 2,17 | −1,32 |
| 50 | 2026-09-29 | PETR4 | compra | 10:45 | 10:50 @ 48,54 | 48,07 | 49,43 | 16:45 @ 49,03 | horário | 15 | +R$ 7,01 | 1,04 |
| 51 | 2026-09-29 | BBAS3 | compra | 10:50 | 10:55 @ 21,63 | 21,44 | 21,99 | 12:10 @ 21,99 | alvo | 34 | +R$ 11,90 | 1,94 |
| 52 | 2026-09-29 | ITUB4 | compra | 11:05 | 11:10 @ 41,83 | 41,64 | 42,12 | 11:30 @ 41,61 | stop | 17 | −R$ 4,07 | −1,50 |
| 53 | 2026-09-30 | ITUB4 | compra | 10:55 | 11:00 @ 43,25 | 43,02 | 43,65 | 11:20 @ 43,65 | alvo | 17 | +R$ 6,46 | 1,81 |
| 54 | 2026-09-30 | VALE3 | compra | 11:05 | 11:10 @ 70,71 | 70,32 | 71,46 | 11:25 @ 70,29 | stop | 10 | −R$ 4,52 | −1,19 |
| 55 | 2026-09-30 | BBDC4 | compra | 11:15 | 11:20 @ 18,23 | 18,09 | 18,43 | 14:35 @ 18,43 | alvo | 41 | +R$ 7,85 | 1,74 |
| 56 | 2026-10-01 | PETR4 | compra | 10:15 | 10:20 @ 49,83 | 49,53 | 50,38 | 10:25 @ 49,50 | stop | 15 | −R$ 5,29 | −1,26 |
| 57 | 2026-10-01 | BOVA11 | compra | 10:15 | 10:20 @ 184,24 | 183,74 | 185,19 | 10:25 @ 183,71 | stop | 4 | −R$ 2,46 | −1,28 |
| 58 | 2026-10-01 | BBDC4 | compra | 10:20 | 10:25 @ 18,59 | 18,48 | 18,78 | 11:00 @ 18,45 | stop | 40 | −R$ 5,94 | −1,49 |
| 59 | 2026-10-02 | BOVA11 | compra | 15:10 | 15:15 @ 187,59 | 187,00 | 188,72 | 16:10 @ 188,72 | alvo | 3 | +R$ 3,13 | 1,83 |
| 60 | 2026-10-02 | VALE3 | compra | 16:00 | 16:05 @ 71,37 | 71,01 | 71,98 | 16:45 @ 71,65 | horário | 10 | +R$ 2,47 | 0,77 |
| 61 | 2026-10-05 | PETR4 | compra | 10:15 | 10:20 @ 54,61 | 53,65 | 56,50 | 13:35 @ 56,50 | alvo | 10 | +R$ 18,64 | 1,96 |
| 62 | 2026-10-05 | VALE3 | compra | 10:15 | 10:20 @ 73,70 | 72,86 | 75,24 | 10:30 @ 72,83 | stop | 10 | −R$ 9,04 | −1,14 |
| 63 | 2026-10-05 | BBAS3 | compra | 10:15 | 10:20 @ 26,56 | 25,62 | 28,39 | 16:45 @ 26,58 | horário | 10 | +R$ 0,08 | 0,01 |
| 64 | 2026-10-06 | ITUB4 | compra | 10:15 | 10:20 @ 50,63 | 50,02 | 51,82 | 10:30 @ 49,99 | stop | 14 | −R$ 9,28 | −1,11 |
| 65 | 2026-10-06 | BBDC4 | compra | 10:15 | 10:20 @ 22,73 | 22,30 | 23,53 | 11:15 @ 22,27 | stop | 24 | −R$ 11,29 | −1,15 |
| 66 | 2026-10-07 | BBAS3 | compra | 10:15 | 10:20 @ 24,74 | 24,45 | 25,26 | 10:40 @ 24,42 | stop | 30 | −R$ 9,94 | −1,23 |
| 67 | 2026-10-07 | BOVA11 | compra | 10:15 | 10:20 @ 203,18 | 202,56 | 204,52 | 10:30 @ 202,53 | stop | 3 | −R$ 2,23 | −1,14 |
| 68 | 2026-10-07 | ITUB4 | compra | 10:20 | 10:25 @ 50,56 | 50,36 | 50,97 | 10:50 @ 50,33 | stop | 14 | −R$ 3,54 | −1,27 |
| 69 | 2026-10-08 | PETR4 | compra | 10:30 | 10:35 @ 55,72 | 55,32 | 56,47 | 10:40 @ 55,29 | stop | 13 | −R$ 5,92 | −1,20 |
| 70 | 2026-10-08 | VALE3 | compra | 10:30 | 10:35 @ 68,65 | 68,06 | 69,75 | 12:45 @ 68,03 | stop | 10 | −R$ 6,51 | −1,16 |
| 71 | 2026-10-08 | ITUB4 | compra | 10:45 | 10:50 @ 49,31 | 49,07 | 49,70 | 11:30 @ 49,70 | alvo | 15 | +R$ 5,51 | 1,75 |
| 72 | 2026-10-09 | PETR4 | compra | 10:40 | 10:45 @ 55,67 | 55,39 | 56,18 | 11:05 @ 56,18 | alvo | 13 | +R$ 6,30 | 1,86 |
| 73 | 2026-10-09 | BOVA11 | compra | 10:55 | 11:00 @ 205,53 | 204,91 | 206,71 | 11:00 @ 204,88 | stop | 3 | −R$ 2,23 | −1,24 |
| 74 | 2026-10-09 | ITUB4 | compra | 11:40 | 11:45 @ 50,25 | 49,94 | 50,81 | 11:50 @ 49,91 | stop | 14 | −R$ 5,08 | −1,25 |
| 75 | 2026-10-13 | PETR4 | compra | 10:30 | 10:35 @ 56,54 | 56,03 | 57,51 | 16:45 @ 56,64 | horário | 13 | +R$ 0,96 | 0,15 |
| 76 | 2026-10-13 | BOVA11 | compra | 10:30 | 10:35 @ 204,21 | 203,54 | 205,50 | 13:25 @ 203,51 | stop | 3 | −R$ 2,38 | −1,22 |
| 77 | 2026-10-13 | ITUB4 | compra | 10:35 | 10:40 @ 49,91 | 49,59 | 50,49 | 10:45 @ 49,56 | stop | 15 | −R$ 5,59 | −1,24 |
| 78 | 2026-10-14 | PETR4 | compra | 10:20 | 10:25 @ 57,49 | 57,07 | 58,28 | 16:45 @ 57,86 | horário | 13 | +R$ 4,47 | 0,86 |
| 79 | 2026-10-14 | BOVA11 | compra | 10:35 | 10:40 @ 201,61 | 201,16 | 202,43 | 10:40 @ 201,13 | stop | 3 | −R$ 1,72 | −1,36 |
| 80 | 2026-10-14 | BBDC4 | compra | 14:05 | 14:10 @ 20,91 | 20,73 | 21,24 | 16:45 @ 20,79 | horário | 35 | −R$ 4,54 | −0,76 |
| 81 | 2026-10-15 | PETR4 | compra | 10:20 | 10:25 @ 57,95 | 57,62 | 58,52 | 10:30 @ 57,59 | stop | 12 | −R$ 4,64 | −1,29 |
| 82 | 2026-10-15 | VALE3 | compra | 10:35 | 10:40 @ 66,22 | 65,86 | 66,88 | 13:45 @ 65,83 | stop | 11 | −R$ 4,62 | −1,24 |
| 83 | 2026-10-15 | BBDC4 | compra | 10:45 | 10:50 @ 20,60 | 20,47 | 20,80 | 11:20 @ 20,80 | alvo | 36 | +R$ 6,86 | 1,73 |
| 84 | 2026-10-16 | PETR4 | compra | 10:15 | 10:20 @ 57,99 | 57,70 | 58,52 | 11:05 @ 57,33 | stop | 12 | −R$ 8,24 | −2,54 |
| 85 | 2026-10-16 | BOVA11 | compra | 10:15 | 10:20 @ 202,35 | 201,04 | 204,92 | 14:05 @ 201,01 | stop | 3 | −R$ 4,30 | −1,11 |
| 86 | 2026-10-16 | VALE3 | compra | 10:55 | 11:00 @ 66,83 | 66,33 | 67,77 | 14:50 @ 66,30 | stop | 11 | −R$ 6,17 | −1,17 |
| 87 | 2026-10-19 | ITUB4 | compra | 10:15 | 10:20 @ 48,70 | 48,41 | 49,25 | 10:30 @ 48,38 | stop | 15 | −R$ 5,13 | −1,22 |
| 88 | 2026-10-19 | BBAS3 | compra | 10:15 | 10:20 @ 24,18 | 24,00 | 24,52 | 11:50 @ 23,97 | stop | 31 | −R$ 6,85 | −1,30 |
| 89 | 2026-10-19 | BOVA11 | compra | 10:15 | 10:20 @ 204,12 | 203,68 | 204,95 | 10:20 @ 203,65 | stop | 3 | −R$ 1,69 | −1,34 |
| 90 | 2026-10-20 | BBDC4 | compra | 10:15 | 10:20 @ 20,59 | 20,44 | 20,86 | 10:25 @ 20,41 | stop | 36 | −R$ 6,82 | −1,35 |
| 91 | 2026-10-20 | ITUB4 | compra | 11:00 | 11:05 @ 48,89 | 48,55 | 49,49 | 16:45 @ 48,82 | horário | 15 | −R$ 1,39 | −0,30 |
| 92 | 2026-10-20 | BOVA11 | compra | 11:00 | 11:05 @ 205,07 | 204,65 | 205,82 | 11:10 @ 204,62 | stop | 3 | −R$ 1,63 | −1,40 |
| 93 | 2026-10-21 | PETR4 | compra | 10:30 | 10:35 @ 58,30 | 58,02 | 58,80 | 10:35 @ 57,99 | stop | 12 | −R$ 4,04 | −1,30 |
| 94 | 2026-10-22 | PETR4 | compra | 10:20 | 10:25 @ 58,59 | 58,35 | 59,01 | 10:30 @ 58,32 | stop | 12 | −R$ 3,56 | −1,35 |
| 95 | 2026-10-22 | ITUB4 | compra | 11:00 | 11:05 @ 48,74 | 48,49 | 49,25 | 11:20 @ 48,46 | stop | 15 | −R$ 4,54 | −1,21 |
| 96 | 2026-10-23 | PETR4 | compra | 10:20 | 10:25 @ 58,61 | 58,26 | 59,19 | 10:45 @ 59,19 | alvo | 12 | +R$ 6,63 | 1,78 |
| 97 | 2026-10-23 | BOVA11 | compra | 10:25 | 10:30 @ 201,52 | 201,10 | 202,15 | 10:30 @ 201,07 | stop | 3 | −R$ 1,63 | −1,55 |
| 98 | 2026-10-23 | VALE3 | compra | 10:30 | 10:35 @ 62,01 | 61,69 | 62,60 | 11:05 @ 61,66 | stop | 12 | −R$ 4,54 | −1,26 |
| 99 | 2026-10-27 | ITUB4 | compra | 10:15 | 10:20 @ 42,18 | 42,00 | 42,51 | 10:20 @ 41,97 | stop | 17 | −R$ 3,90 | −1,35 |
| 100 | 2026-10-27 | BBAS3 | compra | 10:30 | 10:35 @ 18,20 | 18,01 | 18,53 | 10:50 @ 17,98 | stop | 41 | −R$ 9,36 | −1,34 |
| 101 | 2026-10-27 | BBDC4 | compra | 10:35 | 10:40 @ 16,22 | 16,06 | 16,51 | 10:50 @ 16,03 | stop | 46 | −R$ 9,08 | −1,32 |
| 102 | 2026-10-29 | PETR4 | compra | 10:30 | 10:35 @ 52,49 | 52,15 | 53,08 | 11:50 @ 52,12 | stop | 14 | −R$ 5,52 | −1,27 |
| 103 | 2026-10-29 | BBAS3 | compra | 10:35 | 10:40 @ 16,89 | 16,76 | 17,10 | 10:55 @ 16,73 | stop | 44 | −R$ 7,38 | −1,52 |
| 104 | 2026-10-29 | BOVA11 | compra | 10:35 | 10:40 @ 168,50 | 168,07 | 169,25 | 10:40 @ 168,04 | stop | 4 | −R$ 2,15 | −1,38 |
| 105 | 2026-10-30 | PETR4 | compra | 10:20 | 10:25 @ 53,06 | 52,60 | 53,95 | 15:15 @ 52,57 | stop | 14 | −R$ 7,20 | −1,14 |
| 106 | 2026-10-30 | VALE3 | compra | 10:25 | 10:30 @ 60,53 | 59,72 | 62,09 | 10:45 @ 62,09 | alvo | 12 | +R$ 18,38 | 1,94 |
| 107 | 2026-10-30 | BOVA11 | compra | 10:30 | 10:35 @ 165,37 | 164,69 | 166,82 | 12:00 @ 164,66 | stop | 4 | −R$ 3,14 | −1,11 |
| 108 | 2026-11-03 | ITUB4 | compra | 10:15 | 10:20 @ 38,52 | 38,29 | 38,95 | 11:20 @ 38,26 | stop | 19 | −R$ 5,28 | −1,26 |
| 109 | 2026-11-03 | VALE3 | compra | 10:25 | 10:30 @ 62,67 | 61,90 | 64,12 | 11:25 @ 61,87 | stop | 11 | −R$ 9,12 | −1,12 |
| 110 | 2026-11-03 | BBDC4 | compra | 10:25 | 10:30 @ 14,07 | 13,84 | 14,48 | 10:55 @ 13,81 | stop | 47 | −R$ 12,52 | −1,27 |
| 111 | 2026-11-04 | BBAS3 | compra | 10:25 | 10:30 @ 16,55 | 16,38 | 16,87 | 10:55 @ 16,35 | stop | 45 | −R$ 9,34 | −1,30 |
| 112 | 2026-11-04 | BOVA11 | compra | 11:30 | 11:35 @ 165,07 | 164,46 | 166,08 | 11:35 @ 164,43 | stop | 4 | −R$ 2,86 | −1,33 |
| 113 | 2026-11-04 | VALE3 | compra | 11:45 | 11:50 @ 61,87 | 61,55 | 62,43 | 12:30 @ 62,43 | alvo | 12 | +R$ 6,38 | 1,83 |
| 114 | 2026-11-05 | BOVA11 | compra | 10:15 | 10:20 @ 165,33 | 164,95 | 165,88 | 10:50 @ 165,88 | alvo | 4 | +R$ 1,90 | 1,53 |
| 115 | 2026-11-05 | ITUB4 | compra | 10:50 | 10:55 @ 39,88 | 39,67 | 40,21 | 11:35 @ 39,64 | stop | 18 | −R$ 4,65 | −1,44 |
| 116 | 2026-11-05 | BBAS3 | compra | 10:55 | 11:00 @ 16,58 | 16,43 | 16,79 | 12:50 @ 16,40 | stop | 45 | −R$ 8,44 | −1,56 |
| 117 | 2026-11-06 | BOVA11 | compra | 10:20 | 10:25 @ 163,81 | 163,53 | 164,41 | 11:10 @ 164,41 | alvo | 4 | +R$ 2,10 | 1,81 |
| 118 | 2026-11-06 | ITUB4 | compra | 10:25 | 10:30 @ 40,11 | 39,95 | 40,38 | 11:30 @ 40,38 | alvo | 18 | +R$ 4,53 | 1,80 |
| 119 | 2026-11-06 | BBDC4 | compra | 10:25 | 10:30 @ 13,88 | 13,78 | 14,05 | 11:15 @ 14,05 | alvo | 54 | +R$ 8,83 | 1,82 |
| 120 | 2026-11-09 | ITUB4 | compra | 10:15 | 10:20 @ 41,36 | 41,11 | 41,81 | 10:30 @ 41,08 | stop | 18 | −R$ 5,38 | −1,30 |
| 121 | 2026-11-09 | BBDC4 | compra | 10:15 | 10:20 @ 14,58 | 14,43 | 14,83 | 11:10 @ 14,40 | stop | 51 | −R$ 9,52 | −1,44 |
| 122 | 2026-11-09 | VALE3 | compra | 10:20 | 10:25 @ 65,21 | 64,95 | 65,61 | 10:50 @ 65,61 | alvo | 11 | +R$ 4,07 | 1,68 |
| 123 | 2026-11-10 | BOVA11 | compra | 10:15 | 10:20 @ 170,62 | 170,30 | 171,17 | 10:20 @ 170,27 | stop | 4 | −R$ 1,71 | −1,48 |
| 124 | 2026-11-10 | PETR4 | compra | 11:50 | 11:55 @ 45,34 | 44,88 | 46,20 | 16:45 @ 45,24 | horário | 16 | −R$ 1,93 | −0,27 |
| 125 | 2026-11-11 | BBDC4 | compra | 10:15 | 10:20 @ 14,77 | 14,67 | 14,95 | 11:30 @ 14,64 | stop | 50 | −R$ 6,84 | −1,52 |
| 126 | 2026-11-11 | BOVA11 | compra | 10:15 | 10:20 @ 169,76 | 169,36 | 170,53 | 16:45 @ 169,64 | horário | 4 | −R$ 0,79 | −0,51 |
| 127 | 2026-11-11 | ITUB4 | compra | 10:20 | 10:25 @ 41,87 | 41,63 | 42,29 | 16:45 @ 41,99 | horário | 17 | +R$ 1,71 | 0,46 |
| 128 | 2026-11-12 | BOVA11 | compra | 10:15 | 10:20 @ 167,99 | 167,60 | 168,78 | 11:45 @ 167,57 | stop | 4 | −R$ 1,99 | −1,27 |
| 129 | 2026-11-12 | PETR4 | compra | 10:20 | 10:25 @ 44,13 | 43,65 | 45,00 | 11:30 @ 43,62 | stop | 17 | −R$ 9,01 | −1,18 |
| 130 | 2026-11-12 | ITUB4 | compra | 10:30 | 10:35 @ 41,52 | 41,28 | 41,92 | 11:35 @ 41,92 | alvo | 18 | +R$ 6,85 | 1,81 |
| 131 | 2026-11-13 | ITUB4 | compra | 10:20 | 10:25 @ 41,93 | 41,75 | 42,30 | 11:25 @ 41,72 | stop | 17 | −R$ 3,90 | −1,27 |
| 132 | 2026-11-13 | BOVA11 | compra | 10:25 | 10:30 @ 169,24 | 168,92 | 169,85 | 10:50 @ 168,89 | stop | 4 | −R$ 1,71 | −1,38 |
| 133 | 2026-11-13 | PETR4 | compra | 10:50 | 10:55 @ 44,97 | 44,78 | 45,24 | 11:40 @ 44,75 | stop | 16 | −R$ 3,85 | −1,60 |
| 134 | 2026-11-17 | ITUB4 | compra | 10:25 | 10:30 @ 41,60 | 41,44 | 41,87 | 11:15 @ 41,41 | stop | 18 | −R$ 3,76 | −1,49 |
| 135 | 2026-11-17 | BBDC4 | compra | 10:55 | 11:00 @ 14,40 | 14,30 | 14,51 | 13:55 @ 14,27 | stop | 52 | −R$ 7,10 | −1,95 |
| 136 | 2026-11-17 | BOVA11 | compra | 10:55 | 11:00 @ 168,25 | 167,54 | 169,61 | 15:10 @ 167,51 | stop | 4 | −R$ 3,27 | −1,18 |
| 137 | 2026-11-18 | BBDC4 | compra | 10:15 | 10:20 @ 14,49 | 14,35 | 14,72 | 12:00 @ 14,32 | stop | 51 | −R$ 9,01 | −1,47 |
| 138 | 2026-11-18 | BBAS3 | compra | 10:15 | 10:20 @ 14,69 | 14,54 | 14,94 | 11:10 @ 14,51 | stop | 51 | −R$ 9,52 | −1,44 |
| 139 | 2026-11-18 | ITUB4 | compra | 10:45 | 10:50 @ 40,90 | 40,71 | 41,17 | 11:40 @ 40,68 | stop | 18 | −R$ 4,30 | −1,59 |
| 140 | 2026-11-19 | BOVA11 | compra | 10:15 | 10:20 @ 165,45 | 165,24 | 165,81 | 10:30 @ 165,81 | alvo | 4 | +R$ 1,14 | 1,49 |
| 141 | 2026-11-19 | VALE3 | compra | 10:40 | 10:45 @ 59,58 | 59,36 | 59,97 | 11:00 @ 59,33 | stop | 12 | −R$ 3,33 | −1,39 |
| 142 | 2026-11-19 | BBAS3 | compra | 10:45 | 10:50 @ 14,23 | 14,12 | 14,36 | 11:10 @ 14,36 | alvo | 52 | +R$ 6,42 | 1,54 |
| 143 | 2026-11-23 | BBDC4 | compra | 10:30 | 10:35 @ 13,83 | 13,70 | 14,06 | 13:40 @ 13,67 | stop | 54 | −R$ 8,98 | −1,39 |
| 144 | 2026-11-23 | BBAS3 | compra | 10:30 | 10:35 @ 14,33 | 14,22 | 14,52 | 12:40 @ 14,19 | stop | 52 | −R$ 7,62 | −1,47 |
| 145 | 2026-11-23 | VALE3 | compra | 10:55 | 11:00 @ 58,44 | 58,10 | 59,06 | 12:00 @ 59,06 | alvo | 12 | +R$ 7,12 | 1,85 |
| 146 | 2026-11-24 | ITUB4 | compra | 10:35 | 10:40 @ 40,29 | 40,07 | 40,68 | 11:40 @ 40,68 | alvo | 18 | +R$ 6,68 | 1,86 |
| 147 | 2026-11-24 | PETR4 | compra | 10:40 | 10:45 @ 41,55 | 40,99 | 42,61 | 15:30 @ 40,96 | stop | 18 | −R$ 10,96 | −1,13 |
| 148 | 2026-11-24 | BBDC4 | compra | 10:45 | 10:50 @ 14,07 | 13,88 | 14,40 | 12:35 @ 13,85 | stop | 53 | −R$ 12,00 | −1,33 |
| 149 | 2026-11-25 | PETR4 | compra | 10:30 | 10:35 @ 41,18 | 40,89 | 41,70 | 10:55 @ 40,86 | stop | 18 | −R$ 6,10 | −1,26 |
| 150 | 2026-11-25 | VALE3 | compra | 10:30 | 10:35 @ 55,49 | 55,16 | 56,06 | 10:50 @ 55,13 | stop | 13 | −R$ 5,01 | −1,28 |
| 151 | 2026-11-25 | ITUB4 | compra | 10:30 | 10:35 @ 39,97 | 39,75 | 40,36 | 11:30 @ 39,72 | stop | 18 | −R$ 4,83 | −1,34 |
| 152 | 2026-11-26 | PETR4 | compra | 10:15 | 10:20 @ 42,92 | 42,52 | 43,67 | 14:20 @ 42,49 | stop | 17 | −R$ 7,64 | −1,18 |
| 153 | 2026-11-26 | BBDC4 | compra | 10:15 | 10:20 @ 15,00 | 14,74 | 15,46 | 16:45 @ 15,25 | horário | 41 | +R$ 9,96 | 1,01 |
| 154 | 2026-11-26 | BBAS3 | compra | 10:15 | 10:20 @ 15,35 | 15,17 | 15,62 | 11:15 @ 15,62 | alvo | 48 | +R$ 12,62 | 1,75 |
| 155 | 2026-11-27 | BBAS3 | compra | 10:15 | 10:20 @ 18,14 | 17,71 | 18,97 | 11:15 @ 17,68 | stop | 23 | −R$ 10,77 | −1,11 |

### A3. WIN só compra, sem filtro (preços em pontos, proxy ^BVSP; 1 contrato)

| # | data | ativo | lado | sinal | entrada | stop | alvo | saída | motivo | qtd | líquido | R líq. |
|---:|---|---|---|---|---|---:|---:|---|---|---:|---:|---:|
| 1 | 2026-09-01 | WIN (proxy ^BVSP) | compra | 10:30 | 10:35 @ 178648 | 177890 | 179955 | 11:00 @ 179955 | alvo | 1 | +R$ 260,98 | 1,90 |
| 2 | 2026-09-02 | WIN (proxy ^BVSP) | compra | 10:20 | 10:25 @ 181258 | 180345 | 182920 | 10:40 @ 182920 | alvo | 1 | +R$ 331,89 | 1,94 |
| 3 | 2026-09-03 | WIN (proxy ^BVSP) | compra | 10:20 | 10:25 @ 188617 | 186565 | 192770 | 11:30 @ 186555 | stop | 1 | −R$ 412,88 | −1,00 |
| 4 | 2026-09-04 | WIN (proxy ^BVSP) | compra | 11:20 | 11:25 @ 185250 | 184650 | 186525 | 13:20 @ 186525 | alvo | 1 | +R$ 254,53 | 2,04 |
| 5 | 2026-09-08 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 188383 | 186735 | 191910 | 16:45 @ 187627 | horário | 1 | −R$ 151,60 | −0,44 |
| 6 | 2026-09-10 | WIN (proxy ^BVSP) | compra | 11:00 | 11:05 @ 185758 | 185140 | 186870 | 11:35 @ 186870 | alvo | 1 | +R$ 221,96 | 1,93 |
| 7 | 2026-09-15 | WIN (proxy ^BVSP) | compra | 12:15 | 12:20 @ 186538 | 185980 | 187515 | 14:00 @ 187515 | alvo | 1 | +R$ 194,88 | 1,91 |
| 8 | 2026-09-16 | WIN (proxy ^BVSP) | compra | 12:40 | 12:45 @ 186522 | 186215 | 187315 | 12:45 @ 186205 | stop | 1 | −R$ 63,82 | −0,87 |
| 9 | 2026-09-17 | WIN (proxy ^BVSP) | compra | 12:35 | 12:40 @ 186319 | 185855 | 187035 | 16:45 @ 186266 | horário | 1 | −R$ 11,14 | −0,14 |
| 10 | 2026-09-21 | WIN (proxy ^BVSP) | compra | 10:30 | 10:35 @ 186654 | 185860 | 188320 | 10:50 @ 185850 | stop | 1 | −R$ 161,24 | −0,98 |
| 11 | 2026-09-22 | WIN (proxy ^BVSP) | compra | 14:50 | 14:55 @ 186635 | 185810 | 188775 | 16:45 @ 187597 | horário | 1 | +R$ 191,75 | 0,97 |
| 12 | 2026-09-23 | WIN (proxy ^BVSP) | compra | 10:20 | 10:25 @ 187468 | 186735 | 188975 | 11:55 @ 186725 | stop | 1 | −R$ 149,05 | −1,00 |
| 13 | 2026-09-28 | WIN (proxy ^BVSP) | compra | 11:20 | 11:25 @ 183540 | 182765 | 185075 | 16:45 @ 183141 | horário | 1 | −R$ 80,28 | −0,52 |
| 14 | 2026-09-29 | WIN (proxy ^BVSP) | compra | 14:40 | 14:45 @ 183229 | 182530 | 184645 | 16:45 @ 183853 | horário | 1 | +R$ 124,34 | 0,88 |
| 15 | 2026-09-30 | WIN (proxy ^BVSP) | compra | 11:20 | 11:25 @ 186802 | 185300 | 189830 | 12:45 @ 185221 | stop | 1 | −R$ 316,68 | −1,05 |
| 16 | 2026-10-01 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 187116 | 186555 | 188180 | 10:25 @ 186545 | stop | 1 | −R$ 114,71 | −1,06 |
| 17 | 2026-10-02 | WIN (proxy ^BVSP) | compra | 14:35 | 14:40 @ 190030 | 188625 | 192765 | 16:45 @ 191626 | horário | 1 | +R$ 318,80 | 1,16 |
| 18 | 2026-10-05 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 207261 | 196145 | 230025 | 16:45 @ 207619 | horário | 1 | +R$ 71,11 | 0,03 |
| 19 | 2026-10-06 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 208794 | 207760 | 210805 | 10:30 @ 207750 | stop | 1 | −R$ 209,34 | −1,03 |
| 20 | 2026-10-07 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 206335 | 205680 | 207315 | 10:30 @ 205670 | stop | 1 | −R$ 133,45 | −1,23 |
| 21 | 2026-10-08 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 205019 | 204455 | 206320 | 10:30 @ 204445 | stop | 1 | −R$ 115,38 | −0,93 |
| 22 | 2026-10-09 | WIN (proxy ^BVSP) | compra | 10:55 | 11:00 @ 208792 | 207480 | 211530 | 16:45 @ 208851 | horário | 1 | +R$ 11,28 | 0,04 |
| 23 | 2026-10-14 | WIN (proxy ^BVSP) | compra | 14:25 | 14:30 @ 206993 | 205375 | 210215 | 16:45 @ 206285 | horário | 1 | −R$ 142,18 | −0,44 |
| 24 | 2026-10-16 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 205452 | 204725 | 206855 | 11:05 @ 204314 | stop | 1 | −R$ 228,01 | −1,61 |
| 25 | 2026-10-19 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 207259 | 206305 | 209155 | 10:30 @ 206295 | stop | 1 | −R$ 193,31 | −1,02 |
| 26 | 2026-10-20 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 207861 | 206545 | 211225 | 16:45 @ 207969 | horário | 1 | +R$ 21,01 | 0,07 |
| 27 | 2026-10-23 | WIN (proxy ^BVSP) | compra | 10:25 | 10:30 @ 204712 | 204245 | 205845 | 10:35 @ 204235 | stop | 1 | −R$ 95,95 | −0,90 |
| 28 | 2026-10-27 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 177883 | 177035 | 179650 | 10:55 @ 177025 | stop | 1 | −R$ 172,18 | −0,99 |
| 29 | 2026-10-29 | WIN (proxy ^BVSP) | compra | 10:45 | 10:50 @ 171237 | 170740 | 172605 | 10:55 @ 170730 | stop | 1 | −R$ 101,95 | −0,82 |
| 30 | 2026-11-04 | WIN (proxy ^BVSP) | compra | 10:25 | 10:30 @ 167588 | 166505 | 169560 | 13:25 @ 166495 | stop | 1 | −R$ 219,07 | −1,08 |
| 31 | 2026-11-05 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 167992 | 167530 | 168795 | 10:55 @ 168795 | alvo | 1 | +R$ 160,04 | 1,90 |
| 32 | 2026-11-06 | WIN (proxy ^BVSP) | compra | 10:20 | 10:25 @ 166429 | 166135 | 167000 | 11:10 @ 167000 | alvo | 1 | +R$ 113,67 | 1,97 |
| 33 | 2026-11-09 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 169900 | 169075 | 171330 | 11:10 @ 169065 | stop | 1 | −R$ 167,50 | −1,11 |
| 34 | 2026-11-10 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 173263 | 172615 | 174350 | 10:40 @ 172605 | stop | 1 | −R$ 132,00 | −1,14 |
| 35 | 2026-11-11 | WIN (proxy ^BVSP) | compra | 10:20 | 10:25 @ 172707 | 171825 | 174500 | 16:45 @ 172360 | horário | 1 | −R$ 69,94 | −0,39 |
| 36 | 2026-11-13 | WIN (proxy ^BVSP) | compra | 10:20 | 10:25 @ 171655 | 171390 | 172225 | 11:50 @ 172225 | alvo | 1 | +R$ 113,46 | 2,04 |
| 37 | 2026-11-17 | WIN (proxy ^BVSP) | compra | 10:25 | 10:30 @ 170253 | 169750 | 171250 | 11:40 @ 171250 | alvo | 1 | +R$ 198,88 | 1,99 |
| 38 | 2026-11-18 | WIN (proxy ^BVSP) | compra | 10:55 | 11:00 @ 169850 | 169430 | 170940 | 11:35 @ 169420 | stop | 1 | −R$ 86,48 | −0,86 |
| 39 | 2026-11-19 | WIN (proxy ^BVSP) | compra | 10:20 | 10:25 @ 168153 | 167835 | 168820 | 11:00 @ 167825 | stop | 1 | −R$ 66,16 | −1,01 |
| 40 | 2026-11-24 | WIN (proxy ^BVSP) | compra | 10:40 | 10:45 @ 166018 | 165320 | 167500 | 11:40 @ 167500 | alvo | 1 | +R$ 295,98 | 2,04 |
| 41 | 2026-11-25 | WIN (proxy ^BVSP) | compra | 10:35 | 10:40 @ 164945 | 164400 | 166305 | 11:30 @ 164390 | stop | 1 | −R$ 111,54 | −0,88 |
| 42 | 2026-11-26 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 172343 | 169170 | 178795 | 16:45 @ 173780 | horário | 1 | +R$ 286,94 | 0,45 |

### A4. WIN compra+venda, sem filtro (pontos; 1 contrato)

| # | data | ativo | lado | sinal | entrada | stop | alvo | saída | motivo | qtd | líquido | R líq. |
|---:|---|---|---|---|---|---:|---:|---|---|---:|---:|---:|
| 1 | 2026-09-01 | WIN (proxy ^BVSP) | compra | 10:30 | 10:35 @ 178648 | 177890 | 179955 | 11:00 @ 179955 | alvo | 1 | +R$ 260,98 | 1,90 |
| 2 | 2026-09-02 | WIN (proxy ^BVSP) | compra | 10:20 | 10:25 @ 181258 | 180345 | 182920 | 10:40 @ 182920 | alvo | 1 | +R$ 331,89 | 1,94 |
| 3 | 2026-09-03 | WIN (proxy ^BVSP) | compra | 10:20 | 10:25 @ 188617 | 186565 | 192770 | 11:30 @ 186555 | stop | 1 | −R$ 412,88 | −1,00 |
| 4 | 2026-09-04 | WIN (proxy ^BVSP) | venda | 10:15 | 10:20 @ 183840 | 184655 | 182330 | 11:10 @ 184665 | stop | 1 | −R$ 165,52 | −1,07 |
| 5 | 2026-09-08 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 188383 | 186735 | 191910 | 16:45 @ 187627 | horário | 1 | −R$ 151,60 | −0,44 |
| 6 | 2026-09-09 | WIN (proxy ^BVSP) | venda | 10:15 | 10:20 @ 186356 | 186885 | 185295 | 10:50 @ 186915 | stop | 1 | −R$ 112,43 | −1,06 |
| 7 | 2026-09-10 | WIN (proxy ^BVSP) | compra | 11:00 | 11:05 @ 185758 | 185140 | 186870 | 11:35 @ 186870 | alvo | 1 | +R$ 221,96 | 1,93 |
| 8 | 2026-09-11 | WIN (proxy ^BVSP) | venda | 10:35 | 10:40 @ 187181 | 187975 | 185260 | 16:45 @ 186840 | horário | 1 | +R$ 67,84 | 0,38 |
| 9 | 2026-09-14 | WIN (proxy ^BVSP) | venda | 10:35 | 10:40 @ 183973 | 185640 | 180315 | 12:05 @ 185650 | stop | 1 | −R$ 335,88 | −0,95 |
| 10 | 2026-09-15 | WIN (proxy ^BVSP) | venda | 10:15 | 10:20 @ 185414 | 185985 | 184270 | 10:30 @ 185995 | stop | 1 | −R$ 116,71 | −1,02 |
| 11 | 2026-09-16 | WIN (proxy ^BVSP) | venda | 10:15 | 10:20 @ 185750 | 186220 | 184750 | 12:30 @ 186230 | stop | 1 | −R$ 96,48 | −0,99 |
| 12 | 2026-09-17 | WIN (proxy ^BVSP) | venda | 10:30 | 10:35 @ 184390 | 185860 | 182195 | 12:15 @ 185870 | stop | 1 | −R$ 296,59 | −1,21 |
| 13 | 2026-09-18 | WIN (proxy ^BVSP) | venda | 10:35 | 10:40 @ 184725 | 185495 | 183450 | 16:45 @ 185301 | horário | 1 | −R$ 115,63 | −0,85 |
| 14 | 2026-09-21 | WIN (proxy ^BVSP) | compra | 10:30 | 10:35 @ 186654 | 185860 | 188320 | 10:50 @ 185850 | stop | 1 | −R$ 161,24 | −0,98 |
| 15 | 2026-09-22 | WIN (proxy ^BVSP) | compra | 14:50 | 14:55 @ 186635 | 185810 | 188775 | 16:45 @ 187597 | horário | 1 | +R$ 191,75 | 0,97 |
| 16 | 2026-09-23 | WIN (proxy ^BVSP) | compra | 10:20 | 10:25 @ 187468 | 186735 | 188975 | 11:55 @ 186725 | stop | 1 | −R$ 149,05 | −1,00 |
| 17 | 2026-09-24 | WIN (proxy ^BVSP) | venda | 12:00 | 12:05 @ 184985 | 185665 | 183840 | 16:00 @ 183840 | alvo | 1 | +R$ 228,55 | 1,88 |
| 18 | 2026-09-25 | WIN (proxy ^BVSP) | venda | 10:15 | 10:20 @ 183384 | 183865 | 182450 | 10:45 @ 182450 | alvo | 1 | +R$ 186,36 | 1,98 |
| 19 | 2026-09-28 | WIN (proxy ^BVSP) | venda | 10:15 | 10:20 @ 182017 | 182770 | 180410 | 11:10 @ 182780 | stop | 1 | −R$ 153,15 | −0,97 |
| 20 | 2026-09-29 | WIN (proxy ^BVSP) | venda | 10:25 | 10:30 @ 181913 | 182535 | 180615 | 10:50 @ 182545 | stop | 1 | −R$ 126,83 | −0,99 |
| 21 | 2026-09-30 | WIN (proxy ^BVSP) | compra | 11:20 | 11:25 @ 186802 | 185300 | 189830 | 12:45 @ 185221 | stop | 1 | −R$ 316,68 | −1,05 |
| 22 | 2026-10-01 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 187116 | 186555 | 188180 | 10:25 @ 186545 | stop | 1 | −R$ 114,71 | −1,06 |
| 23 | 2026-10-02 | WIN (proxy ^BVSP) | venda | 10:50 | 10:55 @ 187046 | 188630 | 183920 | 14:00 @ 188640 | stop | 1 | −R$ 319,38 | −1,02 |
| 24 | 2026-10-05 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 207261 | 196145 | 230025 | 16:45 @ 207619 | horário | 1 | +R$ 71,11 | 0,03 |
| 25 | 2026-10-06 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 208794 | 207760 | 210805 | 10:30 @ 207750 | stop | 1 | −R$ 209,34 | −1,03 |
| 26 | 2026-10-07 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 206335 | 205680 | 207315 | 10:30 @ 205670 | stop | 1 | −R$ 133,45 | −1,23 |
| 27 | 2026-10-08 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 205019 | 204455 | 206320 | 10:30 @ 204445 | stop | 1 | −R$ 115,38 | −0,93 |
| 28 | 2026-10-09 | WIN (proxy ^BVSP) | compra | 10:55 | 11:00 @ 208792 | 207480 | 211530 | 16:45 @ 208851 | horário | 1 | +R$ 11,28 | 0,04 |
| 29 | 2026-10-14 | WIN (proxy ^BVSP) | venda | 11:00 | 11:05 @ 203861 | 205380 | 200470 | 12:50 @ 205390 | stop | 1 | −R$ 306,23 | −0,94 |
| 30 | 2026-10-16 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 205452 | 204725 | 206855 | 11:05 @ 204314 | stop | 1 | −R$ 228,01 | −1,61 |
| 31 | 2026-10-19 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 207259 | 206305 | 209155 | 10:30 @ 206295 | stop | 1 | −R$ 193,31 | −1,02 |
| 32 | 2026-10-20 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 207861 | 206545 | 211225 | 16:45 @ 207969 | horário | 1 | +R$ 21,01 | 0,07 |
| 33 | 2026-10-21 | WIN (proxy ^BVSP) | venda | 10:20 | 10:25 @ 208099 | 208775 | 206475 | 14:20 @ 206475 | alvo | 1 | +R$ 324,34 | 2,12 |
| 34 | 2026-10-22 | WIN (proxy ^BVSP) | venda | 10:45 | 10:50 @ 205162 | 205880 | 203980 | 11:20 @ 203980 | alvo | 1 | +R$ 235,94 | 1,86 |
| 35 | 2026-10-23 | WIN (proxy ^BVSP) | compra | 10:25 | 10:30 @ 204712 | 204245 | 205845 | 10:35 @ 204235 | stop | 1 | −R$ 95,95 | −0,90 |
| 36 | 2026-10-27 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 177883 | 177035 | 179650 | 10:55 @ 177025 | stop | 1 | −R$ 172,18 | −0,99 |
| 37 | 2026-10-28 | WIN (proxy ^BVSP) | venda | 10:15 | 10:20 @ 173920 | 175005 | 172125 | 10:40 @ 172125 | alvo | 1 | +R$ 358,57 | 1,87 |
| 38 | 2026-10-29 | WIN (proxy ^BVSP) | venda | 10:15 | 10:20 @ 170453 | 170745 | 169665 | 10:20 @ 170755 | stop | 1 | −R$ 60,94 | −0,85 |
| 39 | 2026-10-30 | WIN (proxy ^BVSP) | venda | 12:10 | 12:15 @ 167186 | 168185 | 165070 | 13:05 @ 168195 | stop | 1 | −R$ 202,35 | −0,98 |
| 40 | 2026-11-03 | WIN (proxy ^BVSP) | venda | 10:20 | 10:25 @ 165489 | 166740 | 162770 | 16:45 @ 165626 | horário | 1 | −R$ 27,93 | −0,11 |
| 41 | 2026-11-04 | WIN (proxy ^BVSP) | compra | 10:25 | 10:30 @ 167588 | 166505 | 169560 | 13:25 @ 166495 | stop | 1 | −R$ 219,07 | −1,08 |
| 42 | 2026-11-05 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 167992 | 167530 | 168795 | 10:55 @ 168795 | alvo | 1 | +R$ 160,04 | 1,90 |
| 43 | 2026-11-06 | WIN (proxy ^BVSP) | compra | 10:20 | 10:25 @ 166429 | 166135 | 167000 | 11:10 @ 167000 | alvo | 1 | +R$ 113,67 | 1,97 |
| 44 | 2026-11-09 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 169900 | 169075 | 171330 | 11:10 @ 169065 | stop | 1 | −R$ 167,50 | −1,11 |
| 45 | 2026-11-10 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 173263 | 172615 | 174350 | 10:40 @ 172605 | stop | 1 | −R$ 132,00 | −1,14 |
| 46 | 2026-11-11 | WIN (proxy ^BVSP) | compra | 10:20 | 10:25 @ 172707 | 171825 | 174500 | 16:45 @ 172360 | horário | 1 | −R$ 69,94 | −0,39 |
| 47 | 2026-11-13 | WIN (proxy ^BVSP) | compra | 10:20 | 10:25 @ 171655 | 171390 | 172225 | 11:50 @ 172225 | alvo | 1 | +R$ 113,46 | 2,04 |
| 48 | 2026-11-17 | WIN (proxy ^BVSP) | compra | 10:25 | 10:30 @ 170253 | 169750 | 171250 | 11:40 @ 171250 | alvo | 1 | +R$ 198,88 | 1,99 |
| 49 | 2026-11-18 | WIN (proxy ^BVSP) | compra | 10:55 | 11:00 @ 169850 | 169430 | 170940 | 11:35 @ 169420 | stop | 1 | −R$ 86,48 | −0,86 |
| 50 | 2026-11-19 | WIN (proxy ^BVSP) | compra | 10:20 | 10:25 @ 168153 | 167835 | 168820 | 11:00 @ 167825 | stop | 1 | −R$ 66,16 | −1,01 |
| 51 | 2026-11-23 | WIN (proxy ^BVSP) | venda | 10:20 | 10:25 @ 164222 | 165410 | 162225 | 10:55 @ 165420 | stop | 1 | −R$ 240,00 | −1,13 |
| 52 | 2026-11-24 | WIN (proxy ^BVSP) | compra | 10:40 | 10:45 @ 166018 | 165320 | 167500 | 11:40 @ 167500 | alvo | 1 | +R$ 295,98 | 2,04 |
| 53 | 2026-11-25 | WIN (proxy ^BVSP) | compra | 10:35 | 10:40 @ 164945 | 164400 | 166305 | 11:30 @ 164390 | stop | 1 | −R$ 111,54 | −0,88 |
| 54 | 2026-11-26 | WIN (proxy ^BVSP) | compra | 10:15 | 10:20 @ 172343 | 169170 | 178795 | 16:45 @ 173780 | horário | 1 | +R$ 286,94 | 0,45 |
| 55 | 2026-11-27 | WIN (proxy ^BVSP) | venda | 13:15 | 13:20 @ 176665 | 180220 | 169800 | 16:45 @ 177371 | horário | 1 | −R$ 141,70 | −0,20 |
