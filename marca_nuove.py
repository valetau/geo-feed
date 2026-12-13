"""Aggiunge a ogni notizia la data in cui è stata vista per la prima volta (campo primo_visto).
Parte dopo fetch_feeds.py e confronta notizie.json con la versione precedente salvata su GitHub."""
import datetime
import json
import subprocess

EPOCA = "1970-01-01T00:00:00+00:00"


def versione_precedente():
    try:
        testo = subprocess.run(
            ["git", "show", "HEAD:notizie.json"], capture_output=True, text=True, check=True
        ).stdout
        return json.loads(testo)
    except Exception:
        return None


ora = datetime.datetime.now(datetime.timezone.utc).isoformat()
with open("notizie.json", encoding="utf-8") as f:
    nuovo = json.load(f)

vecchio = versione_precedente()
visti = {}
if vecchio:
    base = vecchio.get("aggiornato") or ora
    for fonte in vecchio.get("fonti", []):
        for a in fonte.get("articoli", []):
            visti[a["link"]] = a.get("primo_visto") or base

for fonte in nuovo["fonti"]:
    for a in fonte["articoli"]:
        a["primo_visto"] = visti.get(a["link"], ora if vecchio else EPOCA)

with open("notizie.json", "w", encoding="utf-8") as f:
    json.dump(nuovo, f, ensure_ascii=False, indent=1)
print("notizie.json aggiornato con primo_visto")
