"""Downloads One Piece card data from TCGCSV once and saves a compact data/cards.json.
Meant to run once a day (see sync.yml). Follows TCGCSV's usage guidelines:
custom User-Agent, short pause between requests, only the One Piece category."""
import datetime
import json
import os
import time

import requests

BASE = "https://tcgcsv.com/tcgplayer"
session = requests.Session()
session.headers["User-Agent"] = "BreakCheck/0.1 (personal One Piece card price tool)"


def get(url):
    r = session.get(url, timeout=30)
    r.raise_for_status()
    time.sleep(0.25)
    return r.json().get("results", [])


cats = get(BASE + "/categories")
op = [c for c in cats if "one piece" in (c.get("name", "") + c.get("displayName", "")).lower()]
print("One Piece categories:", [(c["categoryId"], c["name"]) for c in op])
cid = op[0]["categoryId"]

groups = get(f"{BASE}/{cid}/groups")
print("Sets:", len(groups))
print("Set codes:", " | ".join(f"{g.get('abbreviation')}={g['name']}" for g in groups))

cards = []
for g in groups:
    gid = g["groupId"]
    try:
        prods = get(f"{BASE}/{cid}/{gid}/products")
        prices = get(f"{BASE}/{cid}/{gid}/prices")
    except Exception as e:
        print("Skipped", g["name"], "-", e)
        continue
    px = {}
    for p in prices:
        px.setdefault(p["productId"], {})[p.get("subTypeName") or "Normal"] = p.get("marketPrice")
    for p in prods:
        ed = {e["name"]: e["value"] for e in p.get("extendedData", [])}
        if "Number" not in ed and "Rarity" not in ed:
            continue  # sealed product, not a card
        cards.append({
            "id": p["productId"],
            "name": p["name"],
            "num": ed.get("Number", ""),
            "rar": ed.get("Rarity", ""),
            "set": g.get("abbreviation", ""),
            "url": p.get("url", ""),
            "px": px.get(p["productId"], {}),
        })

print("Cards:", len(cards))
print("Rarities:", sorted({c["rar"] for c in cards}))
print("Price types:", sorted({k for c in cards for k in c["px"]}))
print("Sample cards:", json.dumps(cards[:3]))
print("Names with brackets:", sorted({c["name"] for c in cards if "(" in c["name"]})[:25])

os.makedirs("data", exist_ok=True)
with open("data/cards.json", "w") as f:
    json.dump({"updated": datetime.datetime.now(datetime.timezone.utc).isoformat(), "cards": cards}, f, separators=(",", ":"))
