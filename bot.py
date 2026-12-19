import requests, statistics, os, time

BOT_TOKEN = 9033398759:("AAE3Xb0o5_IWOIocTx-j1PHr3P05MYLjtdc")
CHAT_ID = os.getenv(5511540627")
BASE = "https://data-api.binance.vision"

sent = {}  # Dobara signal na bheje is liye
TOP_COINS = []
LAST_TOP_UPDATE = 0

def send(msg):
    try:
        requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", data={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"}, timeout=10)
        print("Signal Bheja:", msg[:60])
    except Exception as e:
        print("Telegram Error:", e)

def get_top_300():
    global TOP_COINS, LAST_TOP_UPDATE
    # Har 1 ghante baad Top 300 update karo
    if time.time() - LAST_TOP_UPDATE < 3600 and TOP_COINS:
        return TOP_COINS
    try:
        print("Top 300 Update Kar Raha Hun...")
        d = requests.get(f"{BASE}/api/v3/ticker/24hr", timeout=15).json()
        coins = [x for x in d if x['symbol'].endswith("USDT") and "UP" not in x['symbol'] and "DOWN" not in x['symbol'] and "BULL" not in x['symbol'] and "BEAR" not in x['symbol']]
        coins = sorted(coins, key=lambda x: float(x['quoteVolume']), reverse=True)[:300]
        TOP_COINS = [c['symbol'] for c in coins]
        LAST_TOP_UPDATE = time.time()
        print(f"Top 300 Mil Gaye: {len(TOP_COINS)} Coins - Pehle 5: {TOP_COINS[:5]}")
        send(f"📊 <b>Top 300 Update Ho Gaye</b>\nTotal Coins: {len(TOP_COINS)}\nTop 5: {', '.join(TOP_COINS[:5])}")
        return TOP_COINS
    except Exception as e:
        print("Top 300 Error:", e)
        return TOP_COINS if TOP_COINS else ["BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","DOGEUSDT"]

def get_klines(symbol, interval, limit=100):
    d = requests.get(f"{BASE}/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}", timeout=10).json()
    closes = [float(x[4]) for x in d]
    highs = [float(x[2]) for x in d]
    lows = [float(x[3]) for x in d]
    vols = [float(x[5]) for x in d]
    return closes, highs, lows, vols

def rsi_calc(c):
    g=[]; l=[]
    for i in range(1,len(c)):
        diff=c[i]-c[i-1]
        g.append(max(diff,0)) if diff>0 else g.append(0)
        l.append(abs(diff)) if diff<0 else l.append(0)
    ag=sum(g[-14:])/14; al=sum(l[-14:])/14
    return 100 if al==0 else 100-(100/(1+ag/al))

def ema_calc(d,p):
    k=2/(p+1); e=d[0]
    for x in d[1:]: e=x*k+e*(1-k)
    return e

def check_7_indicators(closes, highs, lows, vols):
    price=closes[-1]; long=0; short=0; reasons=[]
    # 1. RSI
    r=rsi_calc(closes)
    if r<30: long+=1; reasons.append("RSI Oversold")
    elif r>70: short+=1; reasons.append("RSI Overbought")
    # 2. EMA 50
    if price>ema_calc(closes,50): long+=1; reasons.append("Price>EMA50")
    else: short+=1; reasons.append("Price<EMA50")
    # 3. MACD
    if ema_calc(closes,12)>ema_calc(closes,26): long+=1; reasons.append("MACD Bullish")
    else: short+=1; reasons.append("MACD Bearish")
    # 4. Breakout / Breakdown
    if price>max(highs[-10:-1]): long+=1; reasons.append("Breakout Up")
    elif price<min(lows[-10:-1]): short+=1; reasons.append("Breakdown Down")
    # 5. Volume
    avg=sum(vols[-21:-1])/20 if len(vols)>21 else sum(vols)/len(vols)
    if vols[-1]>avg*1.5:
        if closes[-1]>closes[-2]: long+=1; reasons.append("Vol Pump 1.5x")
        else: short+=1; reasons.append("Vol Dump 1.5x")
    # 6. Bollinger
    sma=sum(closes[-20:])/20; std=statistics.pstdev(closes[-20:])
    if price<=(sma-2*std)*1.01: long+=1; reasons.append("Bollinger Low Touch")
    elif price>=(sma+2*std)*0.99: short+=1; reasons.append("Bollinger High Touch")
    # 7. Stochastic
    lo=min(lows[-14:]); hi=max(highs[-14:]); st=(price-lo)/(hi-lo)*100 if hi!=lo else 50
    if st<20: long+=1; reasons.append("Stoch Oversold")
    elif st>80: short+=1; reasons.append("Stoch Overbought")
    return price, long, short, reasons

def scan_coin(symbol):
    # 3 Timeframe check karega - 1m, 5m, 15m
    for tf in ["1m", "5m", "15m"]:
        try:
            closes, highs, lows, vols = get_klines(symbol, tf)
            price, long, short, reasons = check_7_indicators(closes, highs, lows, vols)
            now = time.time()
            key_long = f"{symbol}_{tf}_L"
            key_short = f"{symbol}_{tf}_S"
            # 5/7 Rule - 15 min me ek hi signal dobara nahi
            if long >= 5 and now - sent.get(key_long, 0) > 900:
                sent[key_long] = now
                sl = price*0.995; tp1 = price*1.01; tp2 = price*1.02
                send(f"🚀 <b>LONG {symbol} | TF {tf} | Score {long}/7</b>\nPrice: {price}\n✅ {', '.join(reasons)}\n🎯 TP1: {tp1:.4f} | TP2: {tp2:.4f}\n🛑 SL: {sl:.4f}\n⏰ Live Scanner - Top 300")
            elif short >= 5 and now - sent.get(key_short, 0) > 900:
                sent[key_short] = now
                sl = price*1.005; tp1 = price*0.99; tp2 = price*0.98
                send(f"🔻 <b>SHORT {symbol} | TF {tf} | Score {short}/7</b>\nPrice: {price}\n✅ {', '.join(reasons)}\n🎯 TP1: {tp1:.4f} | TP2: {tp2:.4f}\n🛑 SL: {sl:.4f}\n⏰ Live Scanner - Top 300")
            # Binance rate limit se bachne ke liye thoda wait
            time.sleep(0.05)
        except Exception as e:
            # print(f"{symbol} {tf} Error {e}")
            time.sleep(0.2)
            continue

# ===== MAIN LIVE SCANNER LOOP =====
send("✅ <b>AlphaX LIVE Scanner ON</b>\nTop 300 Coins\nTF: 1m, 5m, 15m\nRule: 5/7 Indicator = Signal\nHar Waqt Scan Ho Raha Hai...")

while True:
    coins = get_top_300()
    print(f"=== Naya Round Shuru - {len(coins)} Coins Scan - {time.strftime('%H:%M:%S')} ===")
    # 300 coins ko 6 hisso me baant ke scan karega taake Binance block na kare
    for i, coin in enumerate(coins):
        scan_coin(coin)
        if i % 50 == 0:
            print(f"Scanned {i}/{len(coins)} - {coin}")
    print("=== Ek Full Round Khatam - 10 Sec Baad Dobara ===")
    time.sleep(10)
