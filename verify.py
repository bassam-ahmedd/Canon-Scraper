"""Check a candidate against its product page, then validate the finished rows."""
from matcher import parse, compare, body_model, lenses


def check_page(ours, cand):
    """Verdict for one competitor listing, using its page headline and page text, not its URL."""
    theirs = parse(cand["name"])
    if not theirs:
        return "no", "not a camera"
    verdict, reason = compare(ours, theirs)
    if verdict == "no":
        return verdict, reason
    page = cand.get("page")
    if not page:
        return "review", "product page could not be read"
    head, body = page["headline"], page["body"]
    head_model = body_model(head)
    if head_model and head_model != ours["model"]:
        return "review", f"page headline says {head_model}, listing data says {theirs['model']}"
    model = ours["model"]
    head_l, body_l = dict(lenses(head, model)), lenses(body, model)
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
    return compare(ours, {**theirs, "lenses": tuple(resolved)})


def validate(matches):
    """Independent post-run check on accepted links.
    matches: [(row_id, store, our_parse, candidate)] -> {(row_id, store): reason}"""
    bad, by_url = {}, {}
    for row_id, store, ours, c in matches:
        by_url.setdefault(c["url"], []).append((row_id, store))
        theirs = parse(c["name"])
        if not theirs or theirs["model"] != ours["model"]:
            bad[(row_id, store)] = "validation: models differ"
        elif [f for f, _ in theirs["lenses"]] != [f for f, _ in ours["lenses"]] or any(
                x and y and x != y for (_, x), (_, y) in zip(ours["lenses"], theirs["lenses"])):
            bad[(row_id, store)] = "validation: lenses differ"
    # identical products are merged before matching, so a shared URL always means two different rows
    for keys in by_url.values():
        if len(keys) > 1:
            for k in keys:
                bad[k] = "validation: same link used by %d different rows" % len(keys)
    return bad
