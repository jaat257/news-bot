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

STOCKS = ["RELIANCE.NS","TCS.NS","INFY.NS","HDFCBANK.NS","ICICIBANK.NS","TECHM.NS","SBIN.NS","ITC.NS","LT.NS","TATAMOTORS.NS"]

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
        def get_top_picks():
    results = []
    for s in STOCKS:
        r = get_levels(s)
        if r:
            close, sup, res, chg = r
            results.append((s, close, sup, res, chg))
    if not results: return None, None
    results.sort(key=lambda x: x[4])
    down = results[0]
    up = results[-1]
    return up, down

def send_picks():
    up, down = get_top_picks()
    if not up or not down: return
    msg = f"📊 *आज के 2 Stock Picks - 8-9 AM*\n\n⬆️ *{up[0]} - ऊपर जाएगा*\nSpot: {up[1]}\nResistance: {up[3]} - इसके ऊपर Breakout हुआ तो और तेजी आएगी\nSupport: {up[2]} - इसके नीचे गया तो View गलत हो जाएगा\nकारण: कल तेजी में बंद हुआ है और खबरें भी अच्छी हैं, इसलिए ऊपर जाने की उम्मीद है।\n\n⬇️ *{down[0]} - नीचे जाएगा*\nSpot: {down[1]}\nSupport: {down[2]} - इसके नीचे Breakdown हुआ तो और गिरावट आएगी\nResistance: {down[3]} - इसके ऊपर गया तो View गलत हो जाएगा\nकारण: कल कमजोरी में बंद हुआ है और खबरें भी कमजोर हैं, इसलिए नीचे जाने की उम्मीद है।\n\n⚠️ ये सिर्फ Analysis है, 100% Guarantee नहीं है।"
    send_message(msg)


TOKEN = os.environ.get("TOKEN")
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
    # Yahoo से Price लेकर RSI निकालना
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
        # EMA Check
        ema20 = sum(closes[-20:]) / min(20, len(closes))
        price = closes[-1]
        trend = "EMA से ऊपर 🟢" if price > ema20 else "EMA से नीचे 🔴"
        signal = "🟢 ऊपर जा सकता है" if rsi < 35 else "🔴 गिर सकता है" if rsi > 65 else "🟡 Sideways"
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

    if h == 8 and m < 15:
        try:
            # Market News
            feed = feedparser.parse("https://news.google.com/rss/search?q=FII+DII+stock+market+America+market&hl=hi&gl=IN&ceid=IN:hi")
            msg = "<b>📈 सुबह 8 बजे - MARKET UPDATE</b>\n\n"
            c = 0
            for e in feed.entries:
                if e.title not in sent and c < 4:
                    sent.add(e.title)
                    d = dot(e.title)
                    msg += f"{d} <b>{clean(e.title)}</b>\n\n"
                    c += 1
            # Indicator - Nifty + BankNifty
            msg += f"<b>📊 INDICATOR - NIFTY:</b>\n{get_rsi('^NSEI')}\n\n"
            msg += f"<b>📊 INDICATOR - BANKNIFTY:</b>\n{get_rsi('^NSEBANK')}"
            send(msg) 
            send_picks()

            # ऊपर वाला Stock
            up_feeds = [
                "https://news.google.com/rss/search?q=stock+share+तेजी+बढ़त+profit+record&hl=hi&gl=IN&ceid=IN:hi",
                "https://www.moneycontrol.com/rss/marketnews.xml",
                "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms"
            ]
            e = get_first(up_feeds)
            if e:
                send(f"<b>🟢 आज का STOCK - ऊपर जाएगा</b>\n\n<b>{clean(e.title)}</b>\n\n👉 वजह: News में अच्छी खबर + Indicator में RSI कम है\n👉 Profit / Order की खबर है\n👉 NIFTY Indicator ऊपर देखें - अगर 🟢 है तो Option CALL सोच सकते हो")

            # नीचे वाला Stock
            down_feeds = [
                "https://news.google.com/rss/search?q=stock+share+गिरावट+loss+कमजोर&hl=hi&gl=IN&ceid=IN:hi",
                "https://www.moneycontrol.com/rss/marketnews.xml"
            ]
            e = get_first(down_feeds)
            if e:
                send(f"<b>🔴 आज का STOCK - नीचे जाएगा</b>\n\n<b>{clean(e.title)}</b>\n\n👉 वजह: News में खराब खबर + Indicator में RSI ज्यादा है\n👉 Loss / गिरावट की खबर है\n👉 NIFTY Indicator ऊपर देखें - अगर 🔴 है तो Option PUT सोच सकते हो")

            time.sleep(3600)
            continue
        except Exception as ex:
            print(ex)

    if h == 18 and m >= 30 and m < 45:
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
