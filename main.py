import os, json, sys
from datetime import datetime, timezone, timedelta
import gspread
import overrides
from matcher import parse, compare, key_label
from verify import check_page, validate, might_match
from scrapers import scrape_amt, scrape_jarir, scrape_abdulwahed, abdulwahed_page

STORES = [("Jarir", scrape_jarir), ("AbdulWahed", scrape_abdulwahed)]
HEADERS = ["Last Updated", "Match Key", "Product Name", "Our Price (SAR)", "Our Stock", "Our Link",
           "Jarir Price", "Jarir Stock", "Jarir Link",
           "AbdulWahed Price", "AbdulWahed Stock", "AbdulWahed Link",
           "Jarir Title", "AbdulWahed Title", "Other Our Links", "Check Notes"]
# The sheet itself: one tab, the product and three columns per company. HEADERS above stays internal.
SHEET_HEADERS = ["Product"] + [f"{s} {f}" for s in ["AMT"] + [n for n, _ in STORES]
                               for f in ("Price", "Availability", "Link")]
OLD_TABS = ("Review", "Unmatched")  # tabs earlier versions created
THEIRS_TITLE = "Not on AMT - sold by Jarir / AbdulWahed only"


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
        known = overrides.OUR_LENS.get(item["url"], {})
        p["lenses"] = tuple((f, known.get(f, a)) for f, a in p["lenses"])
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

    confirmed = set()
    for i, g in enumerate(groups):
        our_urls = {x["url"] for x in g["items"]}
        for store, _ in STORES:
            ok, proven = [], set()
            for c in comps[store]:
                if not might_match(g["p"], c):
                    continue
                if "page" not in c:
                    c["page"] = loaders[store](c) if store in loaders else None
                verdict, reason = check_page(g["p"], c)
                if verdict == "skip":  # the page shows no kit lens either: not a candidate
                    continue
                hold = overrides.lookup(overrides.HOLD, our_urls, c["url"])
                if verdict != "no" and hold:
                    verdict, reason = "review", hold
                elif verdict == "review" and c.get("page") and overrides.lookup(overrides.CONFIRMED, our_urls, c["url"]):
                    verdict = "match"
                    proven.add(c["url"])
                if verdict == "match":
                    ok.append(c)
                else:
                    flag("Review" if verdict == "review" else "Rejected", store, i, c, reason)
            c = best(ok)
            if c:
                accepted[(i, store)] = c
                if c["url"] in proven:
                    confirmed.add((i, store))

    bad = validate([(i, s, groups[i]["p"], c) for (i, s), c in accepted.items()], confirmed)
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
        our_urls = {x["url"] for x in g["items"]}
        for store, _ in STORES:
            c = accepted.get((i, store))
            if not c:
                continue
            if (i, store) in confirmed:
                notes.append(f"{store}: checked by hand - " + overrides.lookup(overrides.CONFIRMED, our_urls, c["url"]))
            note = overrides.lookup(overrides.NOTES, our_urls, c["url"])
            if note:
                notes.append(f"{store}: please check - {note}")
        if others:
            notes.append(f"{len(others)} duplicate AMT listing(s) merged")
        other_links = " ; ".join(f"{o['price'] or 'no price'} [{o['stock']}] {o['url']}" for o in others)
        rows.append(row + titles + [other_links, "; ".join(notes)])

    seen = {c["url"] for c in accepted.values()} | {r[7] for r in review if r[1] == "Review"}
    unmatched = [[stamp, s, c["name"], c["price"] or "", c["stock"], c["url"]]
                 for s, _ in STORES for c in comps[s] if c["url"] not in seen and parse(c["name"])]
    return rows, review, unmatched


def report(rows, review, gap=0.30):
    """Lines for the run log: duplicate links, rejected or unproven pairs, and big price gaps."""
    cols = [dict(zip(HEADERS, r)) for r in rows]
    links = [c[f"{s} Link"] for c in cols for s, _ in STORES if c[f"{s} Link"]]
    dup = sorted({u for u in links if links.count(u) > 1})
    out = [f"Duplicate store links: {len(dup)}"] + [f"  {u}" for u in dup]
    wrong = [r for r in review if r[8].startswith("validation") or "differs" in r[8]]
    out.append(f"Model or lens mismatches left empty: {len(wrong)}")
    out += [f"  {r[2]} | {r[3]} -> {r[4]} | {r[8]}" for r in wrong]
    gaps = []
    for c in cols:
        prices = {"Our": c["Our Price (SAR)"], **{s: c[f"{s} Price"] for s, _ in STORES}}
        prices = {k: float(v) for k, v in prices.items() if v}
        if len(prices) > 1:
            low, high = min(prices, key=prices.get), max(prices, key=prices.get)
            diff = (prices[high] - prices[low]) / prices[high]
            if diff > gap:
                gaps.append(f"  {c['Match Key']}: {low} {prices[low]:g} is {diff:.0%} below {high} {prices[high]:g}")
    out.append(f"Price gaps above {gap:.0%}: {len(gaps)}")
    return out + gaps


def sheet_rows(rows):
    """Internal rows -> the columns shown in the sheet."""
    out = []
    for r in rows:
        c = dict(zip(HEADERS, r))
        line = [c["Product Name"], c["Our Price (SAR)"], c["Our Stock"], c["Our Link"]]
        for store, _ in STORES:
            line += [c[f"{store} Price"], c[f"{store} Stock"], c[f"{store} Link"]]
        out.append(line)
    return out


def their_only(ours, comps, unmatched):
    """Sheet rows for competitor cameras that are none of our products (AMT columns stay empty).
    A listing that could still be one of ours (match or unproven) is left out."""
    groups = dedupe(ours)
    wanted = {r[5] for r in unmatched}
    items = []  # [parse, {store: candidate}]
    for store, _ in STORES:
        for c in comps[store]:
            if c["url"] not in wanted or any(might_match(g["p"], c) and check_page(g["p"], c)[0] in ("match", "review")
                                             for g in groups):
                continue
            p = parse(c["name"])
            # one row for both stores only for a plain product whose names fully agree
            same = [x for x in items if store not in x[1] and not p["extras"] and compare(x[0], p)[0] == "match"]
            if len(same) == 1:
                same[0][1][store] = c
            else:
                items.append([p, {store: c}])
    out = []
    for p, found in sorted(items, key=lambda x: key_label(x[0])):
        line = [next(iter(found.values()))["name"].strip(), "", "", ""]
        for store, _ in STORES:
            c = found.get(store)
            line += [c["price"] or "", c["stock"], c["url"]] if c else ["", "", ""]
        out.append(line)
    return out


def write(book, title, rows, stamp):
    try:
        ws = book.worksheet(title)
    except gspread.WorksheetNotFound:
        ws = book.add_worksheet(title, rows=1000, cols=len(rows[0]))
    ws.clear()
    ws.resize(rows=max(len(rows), 2), cols=len(rows[0]))
    ws.update(values=rows, range_name="A1", value_input_option="RAW")
    ws.freeze(rows=1)
    ws.update_note("A1", f"Updated {stamp} Riyadh")  # the n8n email checks this date
    for old in book.worksheets():
        if old.title in OLD_TABS:
            book.del_worksheet(old)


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
    extra = their_only(ours, comps, unmatched)
    table = [SHEET_HEADERS] + sheet_rows(rows)
    if extra:
        table += [[THEIRS_TITLE] + [""] * (len(SHEET_HEADERS) - 1)] + extra
    write(book, "Canon", table, stamp)
    print(f"Not on AMT: {len(extra)} rows")
    for r in review:
        print(f"[{r[1]}] {r[2]} | {r[3]} -> {r[7]} | {r[8]}")
    for r in rows:
        if r[-1]:
            print(f"[Note] {r[2]} | {r[-1]}")
    print("\n".join(report(rows, review)))
    print(f"Wrote {len(rows)} rows, {sum(r[1] == 'Review' for r in review)} to review, "
          f"{sum(r[1] == 'Rejected' for r in review)} rejected, {len(unmatched)} unmatched")
    if failed:
        sys.exit(f"No data from: {', '.join(failed)}")  # red run so you notice


if __name__ == "__main__":
    main()
