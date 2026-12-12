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
    # --- Geografia internazionale ---
    ("Geografia internazionale", "AAG", "https://news.aag.org/", "https://news.aag.org/feed/"),
    ("Geografia internazionale", "Geographical (RGS-IBG)", "https://geographical.co.uk/news", "https://geographical.co.uk/news/feed"),
    ("Geografia internazionale", "RGS-IBG – rivista 1475-4959", "https://onlinelibrary.wiley.com/journal/14754959", "https://onlinelibrary.wiley.com/action/showFeed?jc=14754959&type=etoc&feed=rss"),
    ("Geografia internazionale", "RGS-IBG – rivista 1475-5661", "https://onlinelibrary.wiley.com/journal/14755661", "https://onlinelibrary.wiley.com/action/showFeed?jc=14755661&type=etoc&feed=rss"),
    ("Geografia internazionale", "RGS-IBG – rivista 1475-4762", "https://onlinelibrary.wiley.com/journal/14754762", "https://onlinelibrary.wiley.com/action/showFeed?jc=14754762&type=etoc&feed=rss"),
    # --- Dati territoriali, GIS e cartografia ---
    ("Dati territoriali, GIS e cartografia", "ISTAT", "https://www.istat.it/comunicati-stampa/", "https://www.istat.it/feed/"),
    ("Dati territoriali, GIS e cartografia", "IGM", "https://igmi.esercito.difesa.it/", "https://igmi.esercito.difesa.it/feed/"),
    ("Dati territoriali, GIS e cartografia", "Eurostat – dataset", "https://ec.europa.eu/eurostat", "https://ec.europa.eu/eurostat/en/search?p_p_id=estatsearchportlet_WAR_estatsearchportlet&p_p_lifecycle=2&p_p_state=maximized&p_p_mode=view&p_p_resource_id=atom&_estatsearchportlet_WAR_estatsearchportlet_collection=dataset"),
    ("Dati territoriali, GIS e cartografia", "Esri", "https://www.esri.com/about/newsroom/", "https://www.esri.com/about/newsroom/feed/"),
    ("Dati territoriali, GIS e cartografia", "EU Space", "https://eu-space.europa.eu/", "https://eu-space.europa.eu/explore-euspace/rss?type=defis_eusp_news&sort=date&field_defis_eusp_service%5B%5D=463&field_defis_eusp_service%5B%5D=465"),
    ("Dati territoriali, GIS e cartografia", "Master GIS UNIPD", "https://mastergiscience.it/", "https://mastergiscience.it/feed/"),
    # --- Clima, ambiente e geografia fisica ---
    ("Clima, ambiente e geografia fisica", "NASA Science", "https://science.nasa.gov/", "https://science.nasa.gov/feed"),
    ("Clima, ambiente e geografia fisica", "NASA – comunicati", "https://www.nasa.gov/news-release/", "https://www.nasa.gov/news-release/feed/"),
    ("Clima, ambiente e geografia fisica", "NASA Earth Observatory", "https://science.nasa.gov/earth/earth-observatory/", None),
    ("Clima, ambiente e geografia fisica", "IPCC", "https://www.ipcc.ch/news/", "https://www.ipcc.ch/feed/"),
    # --- Riviste scientifiche ---
    ("Riviste scientifiche", "Society for Applied Anthropology – articoli e news", "https://appliedanthro.org/", "https://appliedanthro.org/articles-and-news/feed"),
    ("Riviste scientifiche", "The Cartographic Journal", "https://www.tandfonline.com/journals/ycaj20", "https://www.tandfonline.com/feed/rss/ycaj20"),
    ("Riviste scientifiche", "Practicing Anthropology", "https://www.tandfonline.com/journals/rpay20", "https://www.tandfonline.com/feed/rss/rpay20"),
    ("Riviste scientifiche", "Human Organization", "https://www.tandfonline.com/journals/rhum20", "https://www.tandfonline.com/feed/rss/rhum20"),
    ("Riviste scientifiche", "City", "https://www.tandfonline.com/journals/ccit20", "https://www.tandfonline.com/feed/rss/ccit20"),
    ("Riviste scientifiche", "Community Development", "https://www.tandfonline.com/journals/rcod20", "https://www.tandfonline.com/feed/rss/rcod20"),
    ("Riviste scientifiche", "Housing Policy Debate", "https://www.tandfonline.com/journals/rhpd20", "https://www.tandfonline.com/feed/rss/rhpd20"),
    ("Riviste scientifiche", "Housing Studies", "https://www.tandfonline.com/journals/chos20", "https://www.tandfonline.com/feed/rss/chos20"),
    ("Riviste scientifiche", "Housing, Theory and Society", "https://www.tandfonline.com/journals/shou20", "https://www.tandfonline.com/feed/rss/shou20"),
    ("Riviste scientifiche", "Rivista (codice REUJ20)", "https://www.tandfonline.com/journals/reuj20", "https://www.tandfonline.com/feed/rss/reuj20"),
    ("Riviste scientifiche", "Rivista (codice UREC20)", "https://www.tandfonline.com/journals/urec20", "https://www.tandfonline.com/feed/rss/urec20"),
    ("Riviste scientifiche", "Journal of Urbanism", "https://www.tandfonline.com/journals/rjou20", "https://www.tandfonline.com/feed/rss/rjou20"),
    ("Riviste scientifiche", "Rivista (codice RLSH20)", "https://www.tandfonline.com/journals/rlsh20", "https://www.tandfonline.com/feed/rss/rlsh20"),
    ("Riviste scientifiche", "Rivista (codice YLAN20)", "https://www.tandfonline.com/journals/ylan20", "https://www.tandfonline.com/feed/rss/ylan20"),
    ("Riviste scientifiche", "Rivista (codice RLDS20)", "https://www.tandfonline.com/journals/rlds20", "https://www.tandfonline.com/feed/rss/rlds20"),
    ("Riviste scientifiche", "Rivista (codice CNID20)", "https://www.tandfonline.com/journals/cnid20", "https://www.tandfonline.com/feed/rss/cnid20"),
    ("Riviste scientifiche", "Rivista (codice RPST20)", "https://www.tandfonline.com/journals/rpst20", "https://www.tandfonline.com/feed/rss/rpst20"),
    ("Riviste scientifiche", "Rivista (codice RRMX20)", "https://www.tandfonline.com/journals/rrmx20", "https://www.tandfonline.com/feed/rss/rrmx20"),
    ("Riviste scientifiche", "Rivista (codice RRSO20)", "https://www.tandfonline.com/journals/rrso20", "https://www.tandfonline.com/feed/rss/rrso20"),
    ("Riviste scientifiche", "Social & Cultural Geography", "https://www.tandfonline.com/journals/rscg20", "https://www.tandfonline.com/feed/rss/rscg20"),
    ("Riviste scientifiche", "Urban Policy and Research", "https://www.tandfonline.com/journals/cupr20", "https://www.tandfonline.com/feed/rss/cupr20"),
    ("Riviste scientifiche", "Urban Research & Practice", "https://www.tandfonline.com/journals/rurp20", "https://www.tandfonline.com/feed/rss/rurp20"),
    ("Riviste scientifiche", "Territory, Politics, Governance", "https://www.tandfonline.com/journals/rtpg20", "https://www.tandfonline.com/feed/rss/rtpg20"),
    ("Riviste scientifiche", "Rivista (codice RROB20)", "https://www.tandfonline.com/journals/rrob20", "https://www.tandfonline.com/feed/rss/rrob20"),
    ("Riviste scientifiche", "Rivista (codice RGEO20)", "https://www.tandfonline.com/journals/rgeo20", "https://www.tandfonline.com/feed/rss/rgeo20"),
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
    return (d.feed.get("title") or "").strip(), out[:MAX_PER_SOURCE]


def main():
    fonti, tutti, visti = [], [], set()
    for tema, nome, pagina, feed in SOURCES:
        voce = {"tema": tema, "nome": nome, "pagina": pagina, "stato": "nofeed", "articoli": []}
        try:
            if feed is None:
                feed = discover(pagina)
            if feed:
                titolo_feed, voce["articoli"] = read_feed(feed)
                if nome.startswith("Rivista (codice") and titolo_feed:
                    voce["nome"] = titolo_feed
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
