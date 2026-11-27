"""Each scraper returns [{name, price, stock, url}] for Canon products."""
import os, re, time, json
import requests
from urllib.parse import urlencode
from bs4 import BeautifulSoup

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
AMT_URL = "https://ksa.amt.tv/brand/canon.html"
JARIR_KEY = "key_KcSYfmQTEwRpBnd9"  # Jarir's public Constructor.io search key (as in instax-price-monitor)
AW_GQL = "https://store.awahed.com/graphql"


def to_price(v):
    try:
        p = float(re.sub(r"[^\d.]", "", str(v)))
        return round(p, 2) if p > 0 else None
    except ValueError:
        return None


def zenrows(url, render=True):
    key = os.environ["ZENROWS_API_KEY"]
    err = None
    for attempt in range(3):
        try:
            params = {"apikey": key, "url": url, "premium_proxy": "true", "proxy_country": "sa"}
            if render:
                params["js_render"] = "true"
            r = requests.get("https://api.zenrows.com/v1/", params=params, timeout=75)
            if r.status_code == 200:
                return r.text
            err = f"HTTP {r.status_code}: {r.text[:200]}"
        except requests.RequestException as e:
            err = type(e).__name__
        time.sleep(4 * (attempt + 1))
    raise RuntimeError(f"ZenRows failed for {url}: {err}")


def fetch(url, render=False):
    """Direct request first (free); ZenRows if the store blocks or fails it."""
    try:
        r = requests.get(url, headers={**UA, "Store": "en"}, timeout=30)
        r.raise_for_status()
        return r.text
    except requests.RequestException as e:
        print(f"[direct failed -> ZenRows] {url.split('?')[0]} ({type(e).__name__})")
        return zenrows(url, render)


def parse_amt_page(html):
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select(".product-item, li.item.product")
    out = []
    for card in cards:
        a = card.select_one("a.product-item-link[href]") or card.find("a", href=re.compile(r"\.html"))
        if not a:
            continue
        name = (a.get("title") or "").strip()
        if not name or re.search(r"[؀-ۿ]", name):
            name = a.get_text(" ", strip=True)
        if re.search(r"[؀-ۿ]", name) or "canon" not in name.lower():
            name = a["href"].rstrip("/").split("/")[-1].replace(".html", "").replace("-", " ")
        el = (card.select_one('[data-price-type="finalPrice"]') or card.select_one(".special-price .price")
              or card.select_one(".price"))
        price = to_price(el.get("data-price-amount") or el.get_text()) if el else None
        text = card.get_text(" ", strip=True).lower()
        out_of_stock = "out of stock" in text or "غير متوفر" in text
        out.append({"name": name, "price": price, "url": a["href"],
                    "stock": "Out of stock" if out_of_stock else "In stock"})
    return out


def scrape_amt():
    seen = {}
    for page in range(1, 21):
        items = parse_amt_page(zenrows(AMT_URL if page == 1 else f"{AMT_URL}?p={page}"))
        new = [i for i in items if i["url"] not in seen]
        if not new:
            break
        seen.update({i["url"]: i for i in new})
    return list(seen.values())


def jsonld_offer(html):
    for s in BeautifulSoup(html, "html.parser").find_all("script", type="application/ld+json"):
        try:
            data = json.loads(s.string or "")
        except ValueError:
            continue
        for node in data if isinstance(data, list) else data.get("@graph", [data]):
            if isinstance(node, dict) and node.get("@type") == "Product":
                o = node.get("offers") or {}
                return o[0] if isinstance(o, list) else o
    return {}


def page_evidence(html, body_extra="", use_meta=False):
    """Headline (h1 + <title>) and product text from a product page; None if there is no headline."""
    soup = BeautifulSoup(html, "html.parser")
    parts = [t.get_text(" ", strip=True) for t in (soup.find("h1"), soup.find("title")) if t]
    if not parts:
        return None
    meta = soup.find("meta", attrs={"name": "description"}) if use_meta else None
    body = " ".join(x for x in [body_extra, meta.get("content", "") if meta else ""] if x)
    # separator stops a lens suffix in one part being read onto the next
    return {"headline": " ; ".join(parts), "body": body}


def abdulwahed_page(cand):
    """Fetched only for listings that could match one of our products."""
    try:
        return page_evidence(fetch(cand["url"]), cand.get("description", ""))
    except RuntimeError as e:
        print(f"[abdulwahed] page failed: {cand['url']} ({e})")
        return None


def scrape_jarir():
    results = []
    for page in range(1, 11):
        q = urlencode({"key": JARIR_KEY, "c": "ciojs-client-2.51.0", "i": "canon-price-monitor", "s": "1",
                       "num_results_per_page": 100, "page": page})
        batch = json.loads(fetch(f"https://ac.cnstrc.com/search/canon?{q}")).get("response", {}).get("results", [])
        results += batch
        if len(batch) < 100:
            break
    from matcher import parse
    out = []
    for x in results:
        meta = x.get("data", {})
        name = (meta.get("metadata") or {}).get("name") or x.get("value", "")
        slug = meta.get("url")
        if not slug or not parse(name) or re.search(r"books|-97[89]\d{10}", slug):  # cameras only
            continue
        url = slug if slug.startswith("http") else "https://www.jarir.com/sa-en/" + slug.lstrip("/")
        price, stock = to_price(meta.get("price")), "Unknown"
        evidence = None
        try:
            html = fetch(url)
            evidence = page_evidence(html, use_meta=True)
            offer = jsonld_offer(html)
            price = to_price(offer.get("price")) or price
            av = str(offer.get("availability", "")).lower()
            stock = "In stock" if "instock" in av else "Out of stock" if "outofstock" in av else "Unknown"
        except (requests.RequestException, RuntimeError) as e:
            print(f"[jarir] page failed: {url} ({type(e).__name__})")
        out.append({"name": name, "price": price, "url": url, "stock": stock, "page": evidence})
    return out


def scrape_abdulwahed():
    # 1321 is taken from the category URL; falls back to a text search if it returns nothing
    fields = ("items { name url_key stock_status short_description { html } description { html } "
              "price_range { minimum_price { final_price { value } } } } "
              "page_info { total_pages }")
    for args in ('filter: {category_id: {eq: "1321"}}', 'search: "canon"'):
        out, page, pages = [], 1, 1
        while page <= pages:
            query = f"{{ products({args}, pageSize: 50, currentPage: {page}) {{ {fields} }} }}"
            body = fetch(f"{AW_GQL}?{urlencode({'query': query})}")  # GET so ZenRows can relay it
            data = (json.loads(body).get("data") or {}).get("products")
            if not data:
                print(f"[abdulwahed] no data for {args}: {body[:200]}")
                break
            for it in data["items"]:
                if "canon" not in it["name"].lower():
                    continue
                out.append({"name": it["name"],
                            "price": to_price(it["price_range"]["minimum_price"]["final_price"]["value"]),
                            "stock": "In stock" if it["stock_status"] == "IN_STOCK" else "Out of stock",
                            "url": f"https://www.abdulwahed.com/en/product/{it['url_key']}",
                            "description": BeautifulSoup(" ".join(
                                (it.get(k) or {}).get("html") or "" for k in ("short_description", "description")),
                                "html.parser").get_text(" ", strip=True)})
            pages, page = data["page_info"]["total_pages"], page + 1
        if out:
            return out
    return []
