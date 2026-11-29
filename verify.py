"""Check a candidate against its product page, then validate the finished rows."""
from matcher import parse, compare, body_model, lenses, stabilised


def lens_unnamed(ours, theirs, name):
    """A kit row against a listing whose name gives no lens and does not say body: only the page can tell."""
    if not ours["lenses"] or theirs["lenses"] or "body" in name.lower():
        return False
    return compare(ours, {**theirs, "lenses": ours["lenses"], "is": ours["is"]})[0] != "no"


def might_match(ours, cand):
    """True when the listing is worth opening."""
    theirs = parse(cand["name"])
    return bool(theirs) and (compare(ours, theirs)[0] != "no" or lens_unnamed(ours, theirs, cand["name"]))


def headline_lenses(headline, model):
    """{focal: aperture}; the headline is h1 plus <title>, so keep whichever part states the aperture."""
    found = {}
    for focal, ap in lenses(headline, model):
        found[focal] = ap or found.get(focal, "")
    return found


def check_page(ours, cand):
    """Verdict for one competitor listing, using its page headline and page text, not its URL."""
    theirs = parse(cand["name"])
    if not theirs:
        return "no", "not a camera"
    verdict, reason = compare(ours, theirs)
    unnamed = lens_unnamed(ours, theirs, cand["name"])
    if verdict == "no" and not unnamed:
        return verdict, reason
    page = cand.get("page")
    if not page:
        return "review", "product page could not be read"
    head, body = page["headline"], page["body"]
    head_model = body_model(head)
    if head_model and head_model != ours["model"]:
        return "review", f"page headline says {head_model}, listing data says {theirs['model']}"
    model = ours["model"]
    head_l, body_l = headline_lenses(head, model), lenses(body, model)
    if unnamed:
        if not head_l:
            return "skip", reason
        theirs = {**theirs, "lenses": tuple(sorted(head_l.items()))}
    if not ours["lenses"]:
        return ("review", "page headline shows a kit lens but ours is body only") if head_l else (verdict, reason)
    shown = set(head_l) | {f for f, _ in body_l} | {f for f, _ in theirs["lenses"]}
    resolved = []
    for focal, ap in theirs["lenses"]:
        if focal not in shown:
            return "review", f"{focal} lens not confirmed on the page"
        stated = {a for a in (ap, head_l.get(focal, "")) if a}
        if not stated:
            stated = {a for f, a in body_l if f == focal and a}
        if len(stated) > 1 and focal == "24-105":
            return "review", "page gives two lens versions: " + " and ".join(f"f/{a}" for a in sorted(stated))
        resolved.append((focal, ap or (stated.pop() if len(stated) == 1 else "")))
    for focal in head_l:
        if focal not in {f for f, _ in ours["lenses"]}:
            return "review", f"page headline shows a different lens ({focal})"
    if not any(f in head_l or f in {x for x, _ in body_l} for f, _ in ours["lenses"]):
        return "review", "kit lens not found in the page headline or page text"
    stab = theirs["is"]
    if any(f == "18-55" for f, _ in theirs["lenses"]):  # IS and non-IS kits share this focal range
        head_is = stabilised(head)
        if None not in (stab, head_is) and stab != head_is:
            return "review", "listing name and page headline disagree on IS / non-IS"
        stab = head_is if stab is None else stab
    return compare(ours, {**theirs, "lenses": tuple(resolved), "is": stab})


def validate(matches, confirmed=()):
    """Independent post-run check on accepted links.
    matches: [(row_id, store, our_parse, candidate)] -> {(row_id, store): reason}
    confirmed: (row_id, store) pairs checked by hand, whose store name may omit the lens."""
    bad, by_url = {}, {}
    for row_id, store, ours, c in matches:
        by_url.setdefault(c["url"], []).append((row_id, store))
        theirs = parse(c["name"])
        if theirs and lens_unnamed(ours, theirs, c["name"]):  # then the headline must carry the same kit
            head = (c.get("page") or {}).get("headline", "")
            theirs = {**theirs, "lenses": tuple(sorted(headline_lenses(head, theirs["model"]).items()))}
        if not theirs or theirs["model"] != ours["model"]:
            bad[(row_id, store)] = "validation: models differ"
        elif (row_id, store) not in confirmed and ([f for f, _ in theirs["lenses"]] != [f for f, _ in ours["lenses"]] or any(
                x and y and x != y for (_, x), (_, y) in zip(ours["lenses"], theirs["lenses"]))):
            bad[(row_id, store)] = "validation: lenses differ"
    # identical products are merged before matching, so a shared URL always means two different rows
    for keys in by_url.values():
        if len(keys) > 1:
            for k in keys:
                bad[k] = "validation: same link used by %d different rows" % len(keys)
    return bad
