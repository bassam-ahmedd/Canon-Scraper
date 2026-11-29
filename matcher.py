"""Strict Canon matching: body, kit lens, extras and colour must all agree."""
import re

# Cameras only. An accessory word counts only when no camera/body word comes before it,
# so "Camera with Mount Adapter" stays and "Mount Adapter for EOS C400" is dropped.
ACCESSORY = re.compile(r"\b(battery grip|grip for|mount adapter|lens adapter|control ring|lens collar|collar|remote|"
                       r"shutter release|charger|cage|screen protector|printer|ink|toner|cartridge|paper|"
                       r"binocular|calculator|projector|scanner|case for|bag for|battery for|compatible with)\b", re.I)
NOT_A_CAMERA = re.compile(r"\b(neewer|godox|smallrig|ulanzi|expanded guide|user guide|guide to)\b|"
                          r"^\s*canon\s+(rf|ef)(-s)?\b|\bfor? canon\b|"
                          r"\bcn-[re]\d*\b|\b(prime|cinema) lens\b", re.I)


def is_accessory(name):
    if NOT_A_CAMERA.search(name):
        return True
    m = ACCESSORY.search(name)
    return bool(m) and not re.search(r"\b(camera|camcorder|body)\b", name[:m.start()], re.I)


ROMAN = {"ii": "2", "iii": "3", "iv": "4"}


def _clean(name):
    n = " " + name.lower().replace("–", "-").replace("—", "-") + " "
    n = re.sub(r"\([^()]*\beos ?[a-z]?\d+[^()]*-[^()]*\)", " ", n)  # store codes like (EOSR50-18-45)
    n = re.sub(r"\((mark [iv]+|mk ?[iv]+)\)", r"\1", n)
    n = re.sub(r"\bmark\s*", "mk", n)
    n = re.sub(r"\bmk\s*(iv|iii|ii|[234])\b", lambda m: "mk" + ROMAN.get(m[1], m[1]), n)
    n = re.sub(r"\s+", " ", n)
    # AMT slug names write apertures as "f4 5 6 3" (4.5-6.3) or "f4 7 1" (4-7.1)
    n = re.sub(r"\bf ?(\d) (\d) (\d) (\d)\b", r"f\1.\2-\3.\4", n)
    n = re.sub(r"\bf ?(\d) 7 1\b", r"f\1-7.1", n)
    return re.sub(r"\bf ?(\d) ([1-9])\b", r"f\1.\2", n)


def body_model(name):
    n = _clean(name)
    # (regex, prefix); first hit wins
    for pat, prefix in [
        (r"\bpowershot\s+(v\s?\d+|g\d+\s?x|sx\s?\d+(?:\s?hs)?|zoom|px)\b", "PS"),
        (r"\b(g\d\s?x)\b", "PS"),
        (r"\b(?:ixus)\s?(\d+(?:\s?hs)?)\b", "IXUS"),
        (r"\beos\s+(rp|ra|r\d{0,3}(?:\s?[vc]\b)?|c\d{2,3}|m\d{1,3}|\d{1,4}d)", "EOS"),
        (r"\b(rp|r(?:100|50|10|1|3|5|6|7|8)(?:\s?[vc]\b)?|\d{3,4}d|[5-9]0?d)\b", "EOS"),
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


def variant_24105(tail):
    """RF 24-105 comes as f/4 L IS USM or f/4-7.1 IS STM; read it from the lens suffix."""
    if re.match(r"\s*(?:mm)?\s*(?:l\b|(?:is )?usm\b)", tail):
        return "4"
    return "4-7.1" if re.match(r"\s*(?:mm)?\s*(?:is )?stm\b", tail) else ""


def lenses(name, model):
    """Every kit lens as 'focal@aperture'. PowerShot/camcorder lenses are built in."""
    if not model or not model.startswith("EOS"):
        return ()
    n = _clean(name)
    found = []
    # zooms are recognised with or without "mm" ("18-55", "rf24 105"); primes need "mm"
    hits = list(re.finditer(
        r"(?<![\d.])((?:10|14|15|16|17|18|20|24|28|55|70|75|100) ?[- ] ?"
        r"(?:30|45|50|55|70|85|105|135|150|200|210|240|250|300|400|500))(?!\d)(?: ?mm)?|"
        r"(?<![\d.-])(\d{2,3}) ?mm", n))
    for i, m in enumerate(hits):
        tail = n[m.end(): hits[i + 1].start() if i + 1 < len(hits) else len(n)]
        ap = re.search(r"\bf ?/? ?(\d(?:\.\d)?(?: ?- ?\d(?:\.\d)?)?)", tail)
        focal = re.sub(r" ?[- ] ?", "-", m[1]) if m[1] else m[2]
        ap = ap[1].replace(" ", "").replace(".0", "") if ap else ""
        if not ap and focal == "24-105":
            ap = variant_24105(tail)
        found.append((focal, ap))
    # names often repeat a lens (store code, summary suffix): one entry per focal unless apertures conflict
    stated = {f for f, a in found if a}
    return tuple(sorted({(f, a) for f, a in found if a or f not in stated}))


def extras(name):
    n = _clean(name)
    tags = {
        "creator": r"creat[oe]r|vlog(?:ger|ging)? kit",
        "adapter": r"mount adapter|ef-eos r",
        "bundle": r"\bbundle\b|\bbag\b|memory card|\bsd card\b|\d+\s?gb\b|tripod|\bgrip\b|extra battery|\bmic(?:rophone)?\b",
    }
    return tuple(k for k, p in tags.items() if re.search(p, n))


def colour(name):
    n = _clean(name)
    n = re.sub(r"\bbk\b", "black", re.sub(r"\bsl\b", "silver", n))
    for c in ("white", "silver", "black"):
        if re.search(rf"\b{c}\b", n):
            return c
    return ""


def stabilised(name):
    """False for non-IS (NIS), True for IS, None when the store does not say."""
    n = _clean(name)
    if re.search(r"\bnis\b", n):
        return False
    if re.search(r"\bis\b", n):
        return True
    # EF-S 18-55 "DC" and "III" are the versions without stabiliser
    return False if re.search(r"(?<!\d)18 ?[- ] ?55(?!\d)", n) and re.search(r"\b(dc|iii)\b", n) else None


def parse(name):
    model = body_model(name)
    if not model or is_accessory(name):
        return None
    return {"model": model, "lenses": lenses(name, model), "extras": extras(name), "colour": colour(name), "is": stabilised(name)}


# Focal ranges sold in more than one version: both sides must say which one.
MULTI_VARIANT = {"24-105": "f/4 L or f/4-7.1"}


def compare(a, b):
    """('match' | 'review' | 'no', reason). 'review' means nothing conflicts but something is unproven."""
    if a["model"] != b["model"]:
        return "no", f"model differs: {a['model']} vs {b['model']}"
    if a["extras"] != b["extras"]:
        return "no", "kit extras differ"
    if [f for f, _ in a["lenses"]] != [f for f, _ in b["lenses"]]:
        return "no", "lens kit differs"
    if any(x and y and x != y for (_, x), (_, y) in zip(a["lenses"], b["lenses"])):
        return "no", "lens aperture/variant differs"
    if None not in (a["is"], b["is"]) and a["is"] != b["is"]:
        return "no", "IS / non-IS differs"
    if (a["colour"] or "black") != (b["colour"] or "black"):
        return "no", "colour differs"
    for (focal, x), (_, y) in zip(a["lenses"], b["lenses"]):
        if focal in MULTI_VARIANT and not (x and y):
            who = "our title" if not x else "the store"
            return "review", f"{focal} version ({MULTI_VARIANT[focal]}) not stated by {who}"
        if focal == "18-55" and (a["is"] is None) != (b["is"] is None):
            return "review", "18-55 version (IS or non-IS) stated by one side only"
    return "match", ""


def same_product(a, b):
    return compare(a, b)[0] == "match"


def key_label(p):
    lens = " + ".join(f"{f}mm" + (f" f/{a}" if a else "") for f, a in p["lenses"]) or (
        "Body only" if p["model"].startswith("EOS") else "")
    return " | ".join(x for x in [p["model"], lens, "+".join(p["extras"]), p["colour"]] if x)
