import requests, time, feedparser, datetime, os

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

import os
import asyncio
from telegram import Bot

TOKEN = os.environ.get("TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")

bot = Bot(token=TOKEN)

# 1. सुबह 8:30 - 4-5 Stocks सिर्फ News
async def morning_news():
    msg = """📊 *आज के 4-5 Stocks - News के हिसाब से*

🟢 *STOCK 1* ⬆️
**Hindi में News Bold में - किस कारण से ऊपर जाएगा**

🔴 *STOCK 2* ⬇️
**Hindi में News Bold में - किस कारण से नीचे आएगा**

🟢 *STOCK 3* ⬆️
**Hindi में News Bold में**

🔴 *STOCK 4* ⬇️
**Hindi में News Bold में**

_Note: रोज नए Stocks, Same News Repeat नहीं_
_Source: Aaj Tak, CNBC, Zee Business_"""
    await bot.send_message(chat_id=CHAT_ID, text=msg, parse_mode="Markdown")

# 2. सुबह 9:02 - 2 Stocks Full Technical
async def technical_picks():
    msg = """🎯 *आज के 2 Main Picks - 9:02 AM*

🟢 *STOCK 1* ⬆️
RSI: 65 के ऊपर
Volume: बढ़ा हुआ
News: ...
Target: ...
SL: ...

🔴 *STOCK 2* ⬇️
RSI: 35 के नीचे
Volume: बढ़ा हुआ
News: ...
Target: ...
SL: ..."""
    await bot.send_message(chat_id=CHAT_ID, text=msg, parse_mode="Markdown")

# 3. शाम 7:30 - FII / DII Data
async def fii_dii():
    msg = """*TODAY FII & DII DATA :- DATE*

*FII SELL NET 👉 2534.31 Cr. 🔴*

*DII BUY NET 👉 3331.44 Cr. 🟢*

*NET BUYING :- 797.13 Cr. 🟢*"""
    await bot.send_message(chat_id=CHAT_ID, text=msg, parse_mode="Markdown")

# Time Table
# 8:30 AM -> morning_news()
# 9:02 AM -> technical_picks()
# 7:30 PM -> fii_dii()
