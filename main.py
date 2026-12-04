import os
import re
import requests
from ddgs import DDGS
from datetime import datetime

# ============== CONFIGURATION ==============
DISCORD_WEBHOOK = os.getenv("DISCORD_WEBHOOK")  # On le mettra dans les secrets GitHub

# Mots-clés de recherche (tu pourras en ajouter)
SEARCH_QUERIES = [
    "2026 Panini Select NASCAR Hobby Box",
    "2026 Panini Select NASCAR Blaster",
    "2026 Panini Select NASCAR Mega Box",
    "2026 Panini Donruss NASCAR Hobby Box",
    "2026 Panini Donruss NASCAR Mega Box",
    "2026 Panini Donruss NASCAR Blaster",
    "2026 Panini Track Kings NASCAR Hobby",
    "2026 Panini Immaculate NASCAR Hobby",
    "2026 Panini Flawless NASCAR",
    "2026 Panini Turn Four NASCAR",
    "Panini NASCAR Hobby Box",
    "Panini NASCAR Blaster Box"
]

# Seuils de "prix intéressant" (en USD) - à ajuster selon tes critères
PRICE_THRESHOLDS = {
    "blaster": 40,
    "mega": 65,
    "hobby": 180,
    "immaculate": 400,
    "flawless": 1200,
    "default": 200
}

def extract_price(text: str):
    """Essaie d'extraire un prix en dollars depuis un texte"""
    if not text:
        return None
    # Cherche des patterns du type $49.99 ou 49.99$
    matches = re.findall(r'\$?\s*(\d{1,4}(?:[.,]\d{2})?)', text.replace(",", ""))
    for m in matches:
        try:
            price = float(m.replace(",", "."))
            if 10 < price < 3000:  # filtre les prix absurdes
                return price
        except:
            continue
    return None

def is_interesting(title: str, price: float) -> bool:
    """Décide si le deal est intéressant selon le type de boîte"""
    title_lower = title.lower()
    
    if "blaster" in title_lower:
        return price <= PRICE_THRESHOLDS["blaster"]
    if "mega" in title_lower:
        return price <= PRICE_THRESHOLDS["mega"]
    if "immaculate" in title_lower:
        return price <= PRICE_THRESHOLDS["immaculate"]
    if "flawless" in title_lower:
        return price <= PRICE_THRESHOLDS["flawless"]
    if "hobby" in title_lower:
        return price <= PRICE_THRESHOLDS["hobby"]
    
    return price <= PRICE_THRESHOLDS["default"]

def search_deals():
    """Recherche les deals via DuckDuckGo"""
    deals = []
    seen_links = set()

    with DDGS() as ddgs:
        for query in SEARCH_QUERIES:
            try:
                results = ddgs.text(query, max_results=8, region="us-en")
                for r in results:
                    title = r.get("title", "")
                    link = r.get("href", "")
                    body = r.get("body", "")

                    if not link or link in seen_links:
                        continue
                    seen_links.add(link)

                    # On ne garde que les sites intéressants
                    if not any(x in link.lower() for x in ["ebay", "amazon", "cardgorilla", "theballgame", "columbiasportscard", "tradingcardmarket", "thecardiacs", "blowout", "dacardworld"]):
                        continue

                    price = extract_price(title) or extract_price(body)
                    if price and is_interesting(title, price):
                        deals.append({
                            "title": title[:120],
                            "price": price,
                            "link": link,
                            "source": link.split("/")[2] if "/" in link else "web"
                        })
            except Exception as e:
                print(f"Erreur sur la requête '{query}': {e}")
                continue

    # Trie par prix croissant
    deals.sort(key=lambda x: x["price"])
    return deals[:12]  # On garde les 12 meilleurs

def send_discord(deals):
    """Envoie les deals sur Discord"""
    if not DISCORD_WEBHOOK:
        print("Pas de webhook Discord configuré")
        return

    if not deals:
        # Optionnel : envoyer un message même s'il n'y a rien
        # requests.post(DISCORD_WEBHOOK, json={"content": "🔍 Aucun deal intéressant trouvé aujourd'hui."})
        return

    embeds = []
    for deal in deals[:8]:  # Max 8 embeds
        embeds.append({
            "title": f"${deal['price']:.2f} — {deal['title']}",
            "url": deal["link"],
            "color": 0x00ff88,
            "footer": {"text": deal["source"]}
        })

    payload = {
        "content": f"**🏎️ Nouveaux deals Panini NASCAR détectés** ({datetime.utcnow().strftime('%d/%m/%Y %H:%M')} UTC)",
        "embeds": embeds
    }

    try:
        r = requests.post(DISCORD_WEBHOOK, json=payload, timeout=10)
        print(f"Discord status: {r.status_code}")
    except Exception as e:
        print(f"Erreur Discord: {e}")

def main():
    print("🔍 Recherche des deals Panini NASCAR...")
    deals = search_deals()
    print(f"→ {len(deals)} deals intéressants trouvés")
    send_discord(deals)

if __name__ == "__main__":
    main()
