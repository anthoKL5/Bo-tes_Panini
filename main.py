import os
import re
import requests
from ddgs import DDGS
from datetime import datetime

DISCORD_WEBHOOK = os.getenv("DISCORD_WEBHOOK")

SEARCH_QUERIES = [
    # 2026
    "2026 Panini Select NASCAR Hobby Box",
    "2026 Panini Select NASCAR Blaster",
    "2026 Panini Select NASCAR Mega",
    "2026 Panini Donruss NASCAR Hobby",
    "2026 Panini Donruss NASCAR Mega",
    "2026 Panini Donruss NASCAR Blaster",
    "2026 Panini Track Kings NASCAR",
    "2026 Panini Immaculate NASCAR",
    "2026 Panini Flawless NASCAR",
    "2026 Panini Prizm NASCAR",

    # 2025
    "2025 Panini Select NASCAR Hobby Box",
    "2025 Panini Select NASCAR Blaster",
    "2025 Panini Donruss NASCAR Hobby",
    "2025 Panini Donruss NASCAR Blaster",
    "2025 Panini Prizm NASCAR Hobby",
    "2025 Panini Prizm NASCAR Blaster",
    "2025 Panini National Treasures NASCAR",
    "2025 Panini Turn Four NASCAR",
    "2025 Panini Immaculate NASCAR",

    # 2024
    "2024 Panini Select NASCAR Hobby",
    "2024 Panini Select NASCAR Blaster",
    "2024 Panini Prizm NASCAR Hobby",
    "2024 Panini Prizm NASCAR Blaster",
    "2024 Panini Donruss NASCAR",
    "2024 Panini National Treasures NASCAR",
    "2024 Panini Immaculate NASCAR",

    # 2023
    "2023 Panini Select NASCAR Hobby",
    "2023 Panini Select NASCAR Blaster",
    "2023 Panini Prizm NASCAR Hobby",
    "2023 Panini Prizm NASCAR Blaster",
    "2023 Panini Donruss NASCAR",
    "2023 Panini National Treasures NASCAR",

    # 2022
    "2022 Panini Select NASCAR Hobby",
    "2022 Panini Prizm NASCAR Hobby",
    "2022 Panini Prizm NASCAR Blaster",
    "2022 Panini Donruss NASCAR",
    "2022 Panini National Treasures NASCAR",

    # 2021
    "2021 Panini Prizm NASCAR Hobby",
    "2021 Panini Prizm NASCAR Blaster",
    "2021 Panini Donruss NASCAR",
    "2021 Panini National Treasures NASCAR",
    "2021 Panini Select NASCAR",

    # 2020
    "2020 Panini Prizm NASCAR Hobby",
    "2020 Panini Prizm NASCAR Blaster",
    "2020 Panini Donruss NASCAR",
    "2020 Panini National Treasures NASCAR",

    # 2019
    "2019 Panini Prizm NASCAR Hobby",
    "2019 Panini Prizm NASCAR Blaster",
    "2019 Panini Donruss NASCAR",
    "2019 Panini National Treasures NASCAR",

    # 2018
    "2018 Panini Prizm NASCAR Hobby",
    "2018 Panini Prizm NASCAR Blaster",
    "2018 Panini Donruss NASCAR",
    "2018 Panini National Treasures NASCAR",

    # 2017
    "2017 Panini Prizm NASCAR",
    "2017 Panini Donruss NASCAR",
    "2017 Panini National Treasures NASCAR",

    # 2016
    "2016 Panini Prizm NASCAR",
    "2016 Panini Donruss NASCAR",
    "2016 Panini National Treasures NASCAR",

    # Recherches générales
    "Panini NASCAR Hobby Box",
    "Panini NASCAR Blaster Box",
    "Panini NASCAR Mega Box",
    "Panini Prizm NASCAR Hobby",
    "Panini Select NASCAR Hobby"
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

def is_good_deal(title: str, price: float) -> bool:
    title = title.lower()

    if "blaster" in title:
        return price <= 32
    if "mega" in title:
        return price <= 55
    if "immaculate" in title:
        return price <= 320
    if "flawless" in title:
        return price <= 1100
    if "hobby" in title or "select" in title or "donruss" in title or "track kings" in title or "prizm" in title or "national treasures" in title:
        return price <= 145

    return price <= 100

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

                    if any(x in link.lower() for x in ["youtube", "reddit", "facebook", "twitter", "instagram", "tiktok", "wikipedia", "checklist"]):
                        continue

                    price = extract_price(title) or extract_price(body)
                    if price and is_good_deal(title, price):
                        deals.append({
                            "title": title[:115],
                            "price": price,
                            "link": link
                        })
            except Exception as e:
                print(f"Erreur: {e}")
                continue

    deals.sort(key=lambda x: x["price"])
    return deals[:10]

def send_discord(deals):
    if not DISCORD_WEBHOOK:
        return

    if not deals:
        print("Aucun bon deal → pas de notification")
        return

    embeds = []
    for d in deals:
        embeds.append({
            "title": f"${d['price']:.2f} — {d['title']}",
            "url": d["link"],
            "color": 0x57F287
        })

    payload = {
        "content": f"**🔥 Bons deals Panini NASCAR détectés** ({datetime.utcnow().strftime('%d/%m %H:%M')} UTC)",
        "embeds": embeds
    }

    try:
        requests.post(DISCORD_WEBHOOK, json=payload, timeout=15)
        print(f"{len(deals)} deals envoyés")
    except Exception as e:
        print(f"Erreur Discord: {e}")

def main():
    print("Recherche des bons deals...")
    deals = search_deals()
    print(f"{len(deals)} bons deals trouvés")
    send_discord(deals)

if __name__ == "__main__":
    main()
