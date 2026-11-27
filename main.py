import os, json, sys
from datetime import datetime, timezone, timedelta
import gspread
from matcher import parse, compare, key_label
from verify import check_page, validate
from scrapers import scrape_amt, scrape_jarir, scrape_abdulwahed, abdulwahed_page

STORES = [("Jarir", scrape_jarir), ("AbdulWahed", scrape_abdulwahed)]
HEADERS = ["Last Updated", "Match Key", "Product Name", "Our Price (SAR)", "Our Stock", "Our Link",
           "Jarir Price", "Jarir Stock", "Jarir Link",
           "AbdulWahed Price", "AbdulWahed Stock", "AbdulWahed Link",
           "Jarir Title", "AbdulWahed Title", "Other Our Links", "Check Notes"]
REVIEW_HEADERS = ["Last Updated", "Status", "Store", "Our Product", "Store Title", "Price (SAR)", "Stock",
                  "Link", "Reason"]


def best(cands):
    """In stock first, then cheapest."""
    cands = [c for c in cands if c["price"]]
    return min(cands, key=lambda c: (c["stock"] != "In stock", c["price"])) if cands else None


def dedupe(ours):
    """Merge our listings that are the same product (model, lenses, extras, colour, IS)."""
    groups = []
    for item in ours:
        p = parse(item["name"])
        if not p:
            continue
        ident = (p["model"], p["lenses"], p["extras"], p["colour"] or "black")
        for g in groups:
            if g["ident"] == ident and (None in (g["p"]["is"], p["is"]) or g["p"]["is"] == p["is"]):
                g["items"].append(item)
                if g["p"]["is"] is None:
                    g["p"]["is"] = p["is"]
                break
        else:
            groups.append({"ident": ident, "p": p, "items": [item]})
    for g in groups:  # priced and in stock first, then priced, then in stock
        g["items"].sort(key=lambda i: (not i["price"], i["stock"] != "In stock"))
    return groups


def build(ours, comps, stamp, page_loaders=None):
    """Returns (rows, review, unmatched)."""
    loaders = page_loaders or {}
    groups = dedupe(ours)
    accepted, review = {}, []

    def flag(status, store, i, c, reason):
        review.append([stamp, status, store, groups[i]["items"][0]["name"], c["name"],
                       c["price"] or "", c["stock"], c["url"], reason])

    for i, g in enumerate(groups):
        for store, _ in STORES:
            ok = []
            for c in comps[store]:
                q = parse(c["name"])
                if not q or compare(g["p"], q)[0] == "no":
                    continue
                if "page" not in c:
                    c["page"] = loaders[store](c) if store in loaders else None
                verdict, reason = check_page(g["p"], c)
                if verdict == "match":
                    ok.append(c)
                else:
                    flag("Review" if verdict == "review" else "Rejected", store, i, c, reason)
            c = best(ok)
            if c:
                accepted[(i, store)] = c

    bad = validate([(i, s, groups[i]["p"], c) for (i, s), c in accepted.items()])
    for (i, store), reason in bad.items():
        flag("Review", store, i, accepted.pop((i, store)), reason)

    rows = []
    for i, g in enumerate(groups):
        item, others = g["items"][0], g["items"][1:]
        row = [stamp, key_label(g["p"]), item["name"], item["price"] or "", item["stock"], item["url"]]
        titles, notes = [], []
        for store, _ in STORES:
            c = accepted.get((i, store))
            row += [c["price"], c["stock"], c["url"]] if c else ["", "", ""]
            titles.append(c["name"] if c else "")
            if not c and any(r[2] == store and r[1] == "Review" and r[3] == item["name"] for r in review):
                notes.append(f"{store}: needs review")
        if others:
            notes.append(f"{len(others)} duplicate AMT listing(s) merged")
        other_links = " ; ".join(f"{o['price'] or 'no price'} [{o['stock']}] {o['url']}" for o in others)
        rows.append(row + titles + [other_links, "; ".join(notes)])

    seen = {c["url"] for c in accepted.values()} | {r[7] for r in review if r[1] == "Review"}
    unmatched = [[stamp, s, c["name"], c["price"] or "", c["stock"], c["url"]]
                 for s, _ in STORES for c in comps[s] if c["url"] not in seen and parse(c["name"])]
    return rows, review, unmatched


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
    rows, review, unmatched = build(ours, comps, stamp, {"AbdulWahed": abdulwahed_page})
    if not rows:
        sys.exit("No AMT cameras parsed - sheet left untouched")
    book = gspread.service_account_from_dict(json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])) \
        .open_by_key(os.environ["SHEET_ID"])
    write(book, "Canon", [HEADERS] + rows)
    write(book, "Review", [REVIEW_HEADERS] + review)
    write(book, "Unmatched", [["Last Updated", "Store", "Product Name", "Price (SAR)", "Stock", "Link"]] + unmatched)
    for r in review:
        print(f"[{r[1]}] {r[2]} | {r[3]} -> {r[7]} | {r[8]}")
    print(f"Wrote {len(rows)} rows, {sum(r[1] == 'Review' for r in review)} to review, "
          f"{sum(r[1] == 'Rejected' for r in review)} rejected, {len(unmatched)} unmatched")
    if failed:
        sys.exit(f"No data from: {', '.join(failed)}")  # red run so you notice


if __name__ == "__main__":
    main()
