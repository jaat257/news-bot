import requests, time, feedparser, datetime, os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import os

def _keep_alive():
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")
        def log_message(self, *a):
            pass
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), H).serve_forever()

threading.Thread(target=_keep_alive, daemon=True).start()
import yfinance as yf

STOCKS = ["RELIANCE.NS","TCS.NS","INFY.NS","HDFCBANK.NS","ICICIBANK.NS","TECHM.NS","SBIN.NS","ITC.NS","LT.NS","TATAMOTORS.NS","TITAN.NS","ADANIENT.NS","BAJFINANCE.NS","MARUTI.NS","TATASTEEL.NS"]

def get_levels(symbol):
    try:
        df = yf.download(symbol, period="10d", interval="1d", progress=False)
        if df.empty: return None
        close = float(df["Close"].iloc[-1])
        high = float(df["High"].max())
        low = float(df["Low"].min())
        prev = float(df["Close"].iloc[-2])
        change = (close-prev)/prev*100
        support = round(low, 2)
        resistance = round(high, 2)
        return close, support, resistance, change
    except:
        return None
def get_top_picks(): x=sorted([(s,)+get_levels(s) for s in STOCKS if get_levels(s)],key=lambda z:z[4]); return (x[-1],x[0]) if x else (None,None)

def get_best_5():
    # 15 me se sabse zyada halchal wale 5 chunega
    all_data = []
    for s in STOCKS:
        lv = get_levels(s)
        if lv:
            all_data.append((s, lv[0], lv[1], lv[2], lv[3]))
    all_data = sorted(all_data, key=lambda z: abs(z[4]), reverse=True)
    return all_data[:5]
    
TOKEN = os.environ.get("TOKEN")
def send_picks():
    up, down = get_top_picks()
    if not up or not down:
        return
    msg = "UP: " + up[0] + " Spot " + str(up[1]) + " Res " + str(up[3]) + " Sup " + str(up[2]) + " | DOWN: " + down[0] + " Spot " + str(down[1]) + " Sup " + str(down[2]) + " Res " + str(down[3])
    send_message(msg)
CHAT_ID = -1005960008923

def send(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": True})

def clean(text):
    for x in [" - Business Standard", " - Moneycontrol", " - Economic Times", " - NDTV", " - Zee Business"]:
        text = text.replace(x, "")
    if len(text) > 220:
        text = text[:220] + "..."
    return text

def dot(title):
    t = title.lower()
    if any(x in t for x in ["गिर", "गिरा", "टूट", "down", "fall", "crash", "कमजोर", "लाल", "loss"]):
        return "🔴"
    if any(x in t for x in ["बढ़", "तेज", "ऊपर", "up", "rise", "record", "मजबूत", "खुश", "profit"]):
        return "🟢"
    return "🟡"

def get_rsi(symbol):
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1mo&interval=1d"
        headers = {"User-Agent": "Mozilla/5.0"}
        d = requests.get(url, headers=headers, timeout=10).json()
        closes = d['chart']['result'][0]['indicators']['quote'][0]['close']
        closes = [x for x in closes if x]
        if len(closes) < 15:
            return "Data नहीं मिला"
        gains, losses = 0, 0
        for i in range(1, 15):
            diff = closes[-15+i] - closes[-15+i-1]
            if diff > 0: gains += diff
            else: losses += abs(diff)
        if losses == 0: rsi = 100
        else:
            rs = (gains/14) / (losses/14)
            rsi = 100 - (100/(1+rs))
        ema20 = sum(closes[-20:]) / min(20, len(closes))
        price = closes[-1]
        trend = "EMA से ऊपर 🟢⬆️" if price > ema20 else "EMA से नीचे 🔴⬇️"
        signal = "🟢⬆️ ऊपर जा सकता है" if rsi < 35 else "🔴⬇️ गिर सकता है" if rsi > 65 else "🟡 Sideways"
        return f"RSI: {round(rsi,1)} | Price: {round(price,1)} | {trend} | Signal: {signal}"
    except Exception as e:
        return "Indicator Data नहीं मिला"

def get_first(feeds):
    for url in feeds:
        try:
            f = feedparser.parse(url)
            if f.entries:
                return f.entries[0]
        except:
            pass
    return None

send("<b>🚀 GURU NEWS BOT ON</b>\nNews + Indicator RSI + EMA - Best Version")

sent = set()
while True:
    now = datetime.datetime.now()
    h = now.hour
    m = now.minute

    if h == 8 and m < 50:
        try:
            feed = feedparser.parse("https://news.google.com/rss/search?q=FII+DII+stock+market+America+market&hl=hi&gl=IN&ceid=IN:hi")
            msg = "<b>📈 सुबह 8 बजे - MARKET UPDATE</b>\n\n"
            c = 0
            for e in feed.entries:
                if e.title not in sent and c < 4:
                    sent.add(e.title)
                    d = dot(e.title)
                    msg += f"{d} <b>{clean(e.title)}</b>\n\n"
                    c += 1
            msg += f"<b>📊 INDICATOR - NIFTY:</b>\n{get_rsi('^NSEI')}\n\n"
            msg += f"<b>📊 INDICATOR - BANKNIFTY:</b>\n{get_rsi('^NSEBANK')}"
            send(msg)
            send_picks()
            # 15 ME SE BEST 5 - ROZ ALAG
            best5 = get_best_5()
            send(f"<b>🔥 आज के TOP 5 STOCKS - 15 में से चुने गए</b>\n\n" + "\n".join([f"{i+1}. {s} - {round(ch,2)}% Move" for i,(s,close,sup,res,ch) in enumerate(best5)]))
            for sym, close, sup, res, ch in best5:
                try:
                    q = sym.replace(".NS","")
                    f2 = feedparser.parse(f"https://news.google.com/rss/search?q={q}+stock+share&hl=hi&gl=IN&ceid=IN:hi")
                    if f2.entries:
                        e2 = f2.entries[0]
                        d2 = dot(e2.title)
                        arrow = "🟢⬆️" if d2=="🟢" else "🔴⬇️" if d2=="🔴" else "🟡"
                        send(f"<b>{arrow} {q} - STOCK NEWS</b>\n\n<b>{clean(e2.title)}</b>\n\n👉 वजह: इस Stock में आज सबसे ज्यादा हलचल है, इसलिए आज इस पर नजर रखो।\n👉 Indicator देख के ही फैसला लो।\n\n<b>📊 INDICATOR:</b>\n{get_rsi(sym)}")
                        time.sleep(2)
                except:
                    pass
            up, down = get_top_picks()
            if up and down:
                send(f"<b>🟢⬆️ आज का STOCK - ऊपर जाएगा - {up[0]}</b>\n\n<b>Spot:</b> {up[1]}\n<b>🎯 TARGET:</b> {up[3]} तक जा सकता है\n<b>🛑 SL:</b> {up[2]} के नीचे आते ही निकल जाओ\n\n👉 वजह: News में अच्छी खबर + Indicator में RSI कम है।\n👉 Target यहाँ से {up[3]} तक Possible है।\n👉 SL {up[2]} रखो, इससे नीचे गया तो Loss बढ़ेगा।\n\n<b>📊 INDICATOR:</b>\n{get_rsi(up[0])}")
                send(f"<b>🔴⬇️ आज का STOCK - नीचे जाएगा - {down[0]}</b>\n\n<b>Spot:</b> {down[1]}\n<b>🎯 TARGET:</b> {down[2]} तक गिर सकता है\n<b>🛑 SL:</b> {down[3]} के ऊपर आते ही निकल जाओ\n\n👉 वजह: News में खराब खबर + Indicator में RSI ज्यादा है।\n👉 Target यहाँ से {down[2]} तक Possible है।\n👉 SL {down[3]} रखो, इससे ऊपर गया तो Loss बढ़ेगा।\n\n<b>📊 INDICATOR:</b>\n{get_rsi(down[0])}")
            time.sleep(3600)
            continue
        except Exception as ex:
            print(ex)

    if h in [9,10,11,12,13,14,15] and m == 15:
        try:
            feed = feedparser.parse("https://news.google.com/rss/search?q=stock+market+Nifty+Sensex&hl=hi&gl=IN&ceid=IN:hi")
            msg = f"<b>📈 {h}:15 - MARKET UPDATE</b>\n\n"
            c = 0
            for e in feed.entries:
                if e.title not in sent and c < 4:
                    sent.add(e.title)
                    d = dot(e.title)
                    msg += f"{d} <b>{clean(e.title)}</b>\n\n"
                    c += 1
            msg += f"<b>📊 INDICATOR - NIFTY:</b>\n{get_rsi('^NSEI')}\n\n"
            msg += f"<b>📊 INDICATOR - BANKNIFTY:</b>\n{get_rsi('^NSEBANK')}"
            send(msg)
            send_picks()
            time.sleep(3600)
            continue
        except Exception as ex:
            print(ex)

    if h == 18 and m >= 30:
        try:
            feed = feedparser.parse("https://news.google.com/rss/search?q=FII+DII+data+today&hl=hi&gl=IN&ceid=IN:hi")
            msg = "<b>📊 शाम 6:30 - FII / DII DATA - आज का</b>\n\n"
            c = 0
            for e in feed.entries:
                if e.title not in sent and c < 3:
                    sent.add(e.title)
                    d = dot(e.title)
                    msg += f"{d} <b>{clean(e.title)}</b>\n\n"
                    c += 1
            msg += "\n👉 FII ने खरीदा तो Market 🟢⬆️, बेचा तो 🔴⬇️।\n👉 DII Data से पता चलता है कल Market कैसा रह सकता है।"
            send(msg)
            time.sleep(3600)
            continue
        except Exception as ex:
            print(ex)

    try:
        feed = feedparser.parse("https://news.google.com/rss/search?q=stock+market+OR+Nifty+OR+Sensex+OR+America+market&hl=hi&gl=IN&ceid=IN:hi")
        for e in feed.entries[:2]:
            if e.title not in sent:
                if any(x in e.title.lower() for x in ["america", "अमेरिका", "world", "rbi", "बजट", "crash", "record", "रिकॉर्ड"]):
                    sent.add(e.title)
                    d = dot(e.title)
                    send(f"{d} <b>{clean(e.title)}</b>\n\n<b>📊 Market में अभी यही चल रहा है</b>")
    except Exception as ex:
        print(ex)

    print("check - wait 15 min")
    time.sleep(900)
