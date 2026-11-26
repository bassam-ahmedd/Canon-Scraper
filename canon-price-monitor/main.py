import os, json, sys
from datetime import datetime, timezone, timedelta
import gspread
from matcher import parse, same_product, key_label
from scrapers import scrape_amt, scrape_jarir, scrape_abdulwahed

STORES = [("Jarir", scrape_jarir), ("AbdulWahed", scrape_abdulwahed)]
HEADERS = ["Last Updated", "Match Key", "Product Name", "Our Price (SAR)", "Our Stock", "Our Link",
           "Jarir Price", "Jarir Stock", "Jarir Link",
           "AbdulWahed Price", "AbdulWahed Stock", "AbdulWahed Link"]


def best(cands):
    """In stock first, then cheapest."""
    cands = [c for c in cands if c["price"]]
    return min(cands, key=lambda c: (c["stock"] != "In stock", c["price"])) if cands else None


def build(ours, comps, stamp):
    rows, used = [], set()
    for item in ours:
        p = parse(item["name"])
        if not p:
            continue
        row = [stamp, key_label(p), item["name"], item["price"] or "", item["stock"], item["url"]]
        for store, _ in STORES:
            hits = [c for c in comps[store] if (q := parse(c["name"])) and same_product(p, q)]
            used.update(c["url"] for c in hits)
            c = best(hits)
            row += [c["price"], c["stock"], c["url"]] if c else ["", "", ""]
        rows.append(row)
    unmatched = [[stamp, s, c["name"], c["price"] or "", c["stock"], c["url"]]
                 for s, _ in STORES for c in comps[s] if c["url"] not in used and parse(c["name"])]
    return rows, unmatched


def write(book, title, rows):
    try:
        ws = book.worksheet(title)
    except gspread.WorksheetNotFound:
        ws = book.add_worksheet(title, rows=1000, cols=len(rows[0]))
    ws.clear()
    ws.resize(rows=max(len(rows), 2), cols=len(rows[0]))
    ws.update(values=rows, range_name="A1", value_input_option="RAW")
    ws.freeze(rows=1)


def main():
    stamp = datetime.now(timezone(timedelta(hours=3))).strftime("%Y-%m-%d %H:%M")  # Riyadh
    ours = scrape_amt()
    print(f"AMT: {len(ours)}")
    if not ours:
        sys.exit("AMT returned nothing - sheet left untouched")
    comps, failed = {}, []
    for store, fn in STORES:
        try:
            comps[store] = fn()
        except Exception as e:
            print(f"{store} failed: {e}")
            comps[store] = []
        print(f"{store}: {len(comps[store])}")
        if not comps[store]:
            failed.append(store)
    rows, unmatched = build(ours, comps, stamp)
    if not rows:
        sys.exit("No AMT cameras parsed - sheet left untouched")
    book = gspread.service_account_from_dict(json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])) \
        .open_by_key(os.environ["SHEET_ID"])
    write(book, "Canon", [HEADERS] + rows)
    write(book, "Unmatched", [["Last Updated", "Store", "Product Name", "Price (SAR)", "Stock", "Link"]] + unmatched)
    print(f"Wrote {len(rows)} rows, {len(unmatched)} unmatched")
    if failed:
        sys.exit(f"No data from: {', '.join(failed)}")  # red run so you notice


if __name__ == "__main__":
    main()
