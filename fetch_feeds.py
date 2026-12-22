"""Legge i feed RSS delle fonti e crea notizie.json (per la pagina) e feed.xml (feed RSS unico)."""
import datetime
import email.utils
import json
import os
from html.parser import HTMLParser
from urllib.parse import urljoin
from xml.sax.saxutils import escape

import feedparser
import requests

UA = {"User-Agent": "Mozilla/5.0 (compatible; geo-feed/1.0)"}
MAX_PER_SOURCE = 5
SITE_URL = os.environ.get("SITE_URL", "")

# (tema, nome, pagina, feed)
# feed = None  -> il programma cerca da solo il feed nella pagina
# feed = ""    -> nessun feed, mostra solo il link
# feed = "https://..." -> indirizzo del feed scelto da te
SOURCES = [
    ("Geografia italiana", "SGI - Società Geografica Italiana", "https://societageografica.net/wp/2025/10/10/tutte-le-news/feed/", None),
    ("Geografia italiana", "AGeI - Associazione dei Geografi Italiani", "https://www.ageiweb.it/", None),
    ("Geografia italiana", "CISGE - Centro Italiano per gli Studi Storico Geografici", "https://www.cisge.it/category/ultime-notizie/feed", None),
    ("Geografia italiana", "AIC - Associazione Italiana Cartografia", "https://aic-cartografia.it/category/news/", None),
    ("Geografia internazionale", "Geographical UK", "https://geographical.co.uk/news", None),
    ("Geografia internazionale", "Nature US", "https://www.nature.com/subjects/geography/feed", None),
    ("Geografia internazionale", "School Of Geography & Environment UK", "https://www.geog.ox.ac.uk/news/feed", None),
    ("Geografia internazionale", "RGS-IBG", "https://www.rgs.org/about-us/news/feed", None),
    ("Divulgazione", "Il Post", "https://www.ilpost.it/tag/geografia/feed", None),
    ("Divulgazione", "The Guardian", "https://www.theguardian.com/science/geography/feed", None),
    ("Divulgazione", "The Indipendent", "https://www.independent.co.uk/topic/geography/feed", None),
    ("Divulgazione", "New York Times", "https://www.nytimes.com/topic/subject/geography/feed", None),
    ("Divulgazione", "National Geographic", "https://www.nationalgeographic.com/pages/topic/latest-stories/feed", None),
    ("Università", "Università Padova IT", "https://www.geoscienze.unipd.it/news/feed", None),
    ("Università", "Bristol University UK", "https://www.bristol.ac.uk/geography/news/feed", None),
    ("Clima, ambiente e geografia fisica", "NASA", "https://www.nasa.gov/news", None),
    ("Clima, ambiente e geografia fisica", "ISPRA", "https://www.isprambiente.gov.it/it/news", None),
    ("Clima, ambiente e geografia fisica", "IPCC", "https://www.ipcc.ch/news/feed", None),
    ("Clima, ambiente e geografia fisica", "CNR IGG", "https://www.igg.cnr.it/in-evidenza/", None),
]


class Finder(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found = []

    def handle_starttag(self, tag, attrs):
        if tag != "link":
            return
        a = dict(attrs)
        tipo = (a.get("type") or "").lower()
        if "alternate" in (a.get("rel") or "").lower() and ("rss" in tipo or "atom" in tipo) and a.get("href"):
            self.found.append(a["href"])


def discover(page):
    r = requests.get(page, headers=UA, timeout=20)
    r.raise_for_status()
    f = Finder()
    f.feed(r.text)
    for href in f.found:
        if "comment" not in href.lower():
            return urljoin(page, href)
    return None


def read_feed(url):
    r = requests.get(url, headers=UA, timeout=20)
    r.raise_for_status()
    d = feedparser.parse(r.content)
    out = []
    for e in d.entries:
        t = e.get("published_parsed") or e.get("updated_parsed")
        data = datetime.datetime(*t[:6], tzinfo=datetime.timezone.utc).isoformat() if t else ""
        out.append({"titolo": (e.get("title") or "").strip(), "link": e.get("link") or "", "data": data})
    out.sort(key=lambda x: x["data"], reverse=True)
    return out[:MAX_PER_SOURCE]


def main():
    fonti, tutti, visti = [], [], set()
    for tema, nome, pagina, feed in SOURCES:
        voce = {"tema": tema, "nome": nome, "pagina": pagina, "stato": "nofeed", "articoli": []}
        try:
            if feed is None:
                feed = discover(pagina)
            if feed:
                voce["articoli"] = read_feed(feed)
                voce["stato"] = "ok" if voce["articoli"] else "nofeed"
        except Exception as err:
            print("Problema con", nome, "-", err)
        print(nome, "->", voce["stato"], len(voce["articoli"]))
        fonti.append(voce)
        for a in voce["articoli"]:
            if a["link"] not in visti:
                visti.add(a["link"])
                tutti.append(dict(a, fonte=nome))

    ora = datetime.datetime.now(datetime.timezone.utc)
    with open("notizie.json", "w", encoding="utf-8") as f:
        json.dump({"aggiornato": ora.isoformat(), "fonti": fonti}, f, ensure_ascii=False, indent=1)

    tutti.sort(key=lambda x: x["data"], reverse=True)
    righe = [
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>',
        "<title>geo-feed</title><link>%s</link>" % escape(SITE_URL or "https://github.com"),
        "<description>Notizie di geografia da fonti ufficiali</description>",
    ]
    for a in tutti[:100]:
        pub = ""
        if a["data"]:
            pub = "<pubDate>%s</pubDate>" % email.utils.format_datetime(datetime.datetime.fromisoformat(a["data"]))
        righe.append(
            "<item><title>%s</title><link>%s</link><guid>%s</guid>%s</item>"
            % (escape("[%s] %s" % (a["fonte"], a["titolo"])), escape(a["link"]), escape(a["link"]), pub)
        )
    righe.append("</channel></rss>")
    with open("feed.xml", "w", encoding="utf-8") as f:
        f.write("".join(righe))


if __name__ == "__main__":
    main()
