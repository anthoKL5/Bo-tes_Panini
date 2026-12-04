import os
import re
import requests
from ddgs import DDGS
from datetime import datetime

DISCORD_WEBHOOK = os.getenv("DISCORD_WEBHOOK")

SEARCH_QUERIES = [
    "2026 Panini Select NASCAR Hobby Box",
    "2026 Panini Select NASCAR Blaster",
    "2026 Panini Select NASCAR Mega",
    "2026 Panini Donruss NASCAR Hobby",
    "2026 Panini Donruss NASCAR Mega",
    "2026 Panini Donruss NASCAR Blaster",
    "2026 Panini Track Kings NASCAR",
    "2026 Panini Immaculate NASCAR",
    "Panini NASCAR Hobby Box",
    "Panini NASCAR Blaster Box"
]

def extract_price(text: str):
    if not text:
        return None
    matches = re.findall(r'\$\s*(\d{1,4}(?:[.,]\d{2})?)', text.replace(",", ""))
    for m in matches:
        try:
            price = float(m.replace(",", "."))
            if 15 < price < 2500:
                return price
        except:
            continue
    return None

def search_deals():
    deals = []
    seen = set()

    with DDGS() as ddgs:
        for query in SEARCH_QUERIES:
            try:
                results = ddgs.text(query, max_results=6, region="us-en")
                for r in results:
                    title = r.get("title", "")
                    link = r.get("href", "")
                    body = r.get("body", "")

                    if not link or link in seen:
                        continue
                    seen.add(link)

                    # On accepte presque tous les sites de cartes
                    if any(bad in link.lower() for bad in ["youtube", "reddit", "facebook", "twitter", "instagram", "tiktok", "wikipedia"]):
                        continue

                    price = extract_price(title) or extract_price(body)
                    if price:
                        deals.append({
                            "title": title[:110],
                            "price": price,
                            "link": link
                        })
            except Exception as e:
                print(f"Erreur: {e}")
                continue

    # Trie du moins cher au plus cher
    deals.sort(key=lambda x: x["price"])
    return deals[:10]

def send_discord(deals):
    if not DISCORD_WEBHOOK:
        print("Pas de webhook")
        return

    if not deals:
        payload = {
            "content": f"🔍 **Recherche terminée** ({datetime.utcnow().strftime('%d/%m %H:%M')} UTC)\nAucun deal trouvé pour le moment."
        }
    else:
        embeds = []
        for d in deals:
            embeds.append({
                "title": f"${d['price']:.2f} — {d['title']}",
                "url": d["link"],
                "color": 0x57F287
            })

        payload = {
            "content": f"**🏎️ Deals Panini NASCAR trouvés** ({datetime.utcnow().strftime('%d/%m %H:%M')} UTC)",
            "embeds": embeds
        }

    try:
        r = requests.post(DISCORD_WEBHOOK, json=payload, timeout=15)
        print(f"Discord → {r.status_code}")
    except Exception as e:
        print(f"Erreur Discord: {e}")

def main():
    print("Recherche en cours...")
    deals = search_deals()
    print(f"{len(deals)} deals trouvés")
    send_discord(deals)

if __name__ == "__main__":
    main()
