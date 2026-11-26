"""Strict Canon matching: body, kit lens, extras and colour must all agree."""
import re

ACCESSORY = re.compile(r"\b(printer|ink|toner|cartridge|paper|binocular|calculator|projector|scanner|"
                       r"case for|bag for|battery for|charger for|cage|screen protector|compatible with)\b", re.I)
ROMAN = {"ii": "2", "iii": "3", "iv": "4"}


def _clean(name):
    n = " " + name.lower().replace("–", "-").replace("—", "-") + " "
    n = re.sub(r"\bmark\s*", "mk", n)
    n = re.sub(r"\bmk\s*(iv|iii|ii|[234])\b", lambda m: "mk" + ROMAN.get(m[1], m[1]), n)
    return re.sub(r"\s+", " ", n)


def body_model(name):
    n = _clean(name)
    # (regex, prefix); first hit wins
    for pat, prefix in [
        (r"\bpowershot\s+(v\s?\d+|g\d+\s?x|sx\s?\d+(?:\s?hs)?|zoom|px)\b", "PS"),
        (r"\b(g\d\s?x)\b", "PS"),
        (r"\b(?:ixus)\s?(\d+(?:\s?hs)?)\b", "IXUS"),
        (r"\beos\s+(r\d{0,3}(?:\s?v\b)?|rp|ra|c\d{2,3}|m\d{1,3}|\d{1,4}d)", "EOS"),
        (r"\b(r(?:1|3|5|6|7|8|10|50|100)(?:\s?v\b)?|rp|\d{3,4}d|[5-9]0?d)\b", "EOS"),
        (r"\b(xa\s?\d+|xf\s?\d{3}|legria\s+\w+(?:\s?\d+)?)\b", "VIDEO"),
    ]:
        m = re.search(pat, n)
        if m:
            code = m[1].replace(" ", "").upper()
            mk = re.match(r"\s*mk(\d)", n[m.end():]) or re.match(r"\s*(ii|iii)\b", n[m.end():])
            if mk:
                code += "-MK" + ROMAN.get(mk[1], mk[1])
            return f"{prefix} {code}"
    return None


def lenses(name, model):
    """Every kit lens as 'focal@aperture'. PowerShot/camcorder lenses are built in."""
    if not model or not model.startswith("EOS"):
        return ()
    n = _clean(name)
    found = []
    hits = list(re.finditer(r"(\d{1,3}(?:\s?-\s?\d{1,3})?)\s?mm", n))
    for i, m in enumerate(hits):
        tail = n[m.end(): hits[i + 1].start() if i + 1 < len(hits) else len(n)]
        ap = re.search(r"f\s?/?\s?(\d(?:\.\d)?(?:\s?-\s?\d(?:\.\d)?)?)", tail)
        found.append((m[1].replace(" ", ""), ap[1].replace(" ", "") if ap else ""))
    return tuple(sorted(found))


def extras(name):
    n = _clean(name)
    tags = {
        "creator": r"creator|vlog(?:ging)? kit|content creat",
        "adapter": r"mount adapter|ef-eos r",
        "bundle": r"\bbundle\b|\bbag\b|memory card|\bsd card\b|\d+\s?gb\b|tripod|\bgrip\b|extra battery|\bmic(?:rophone)?\b",
    }
    return tuple(k for k, p in tags.items() if re.search(p, n))


def colour(name):
    n = _clean(name)
    for c in ("white", "silver", "black"):
        if re.search(rf"\b{c}\b", n):
            return c
    return ""


def parse(name):
    model = body_model(name)
    if not model or ACCESSORY.search(name):
        return None
    return {"model": model, "lenses": lenses(name, model), "extras": extras(name), "colour": colour(name)}


def same_product(a, b):
    if a["model"] != b["model"] or a["extras"] != b["extras"]:
        return False
    if [f for f, _ in a["lenses"]] != [f for f, _ in b["lenses"]]:
        return False
    # apertures must agree when both stores state them
    if any(x and y and x != y for (_, x), (_, y) in zip(a["lenses"], b["lenses"])):
        return False
    ca, cb = a["colour"] or "black", b["colour"] or "black"
    return ca == cb


def key_label(p):
    lens = " + ".join(f"{f}mm" + (f" f/{a}" if a else "") for f, a in p["lenses"]) or (
        "Body only" if p["model"].startswith("EOS") else "")
    return " | ".join(x for x in [p["model"], lens, "+".join(p["extras"]), p["colour"]] if x)
