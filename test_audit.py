"""The audit cases, with titles and page headlines as seen on the stores on 2026-11-27."""
from main import build, HEADERS
from verify import validate
from matcher import parse
from scrapers import page_evidence


def item(name, url, price=100, stock="In stock", **extra):
    return {"name": name, "url": url, "price": price, "stock": stock, **extra}


def page(headline, body=""):
    return {"headline": headline, "body": body}


ours = [
    item("Canon PowerShot V1 Digital Camera", "amt/v1"),
    item("canon eos r6 mark iii with rf 24 105 f4 l is usm", "amt/r6m3"),
    item("Canon EOS R6 Mark II Mirrorless Camera with 24-105mm f/4 Lens", "amt/r6m2-f4", 13749.4),
    item("canon eos r6 mark ii v5 rf24 105 f4 7 1 is stm", "amt/r6m2-stm", 10698.45),
    item("Canon EOS 4000D DSLR Camera WITH  18-55 mm", "amt/4000d-a", 1424.85, "Out of stock"),
    item("canon eos 4000d 18 55 dc", "amt/4000d-b", 1348.95, "Out of stock"),
    item("Canon EOS R8 Mirrorless Camera", "amt/r8-a", 5999.55, "Out of stock"),
    item("canon eos r8 body lp e17 kit", "amt/r8-b", None),
    item("canon eos r50 v body rf s14 30mm pz 5ghz", "amt/r50v", 4090.55),
]
comps = {
    "Jarir": [item("Canon EOS R6II Mirrorless Camera, 24.2 MP, with 24 - 105 mm Lens", "jarir/635892", 11799,
                   page=page("Canon EOS R6II Mirrorless Camera", "with 24 - 105 mm Lens"))],
    "AbdulWahed": [
        item("Canon PowerShot V1, Hybrid Camera, Built-in Ultra-Wide-Angle Zoom Lens", "aw/5006327", 4249,
             page=page("Canon PowerShot V10 Vlogging Camera | 4K UHD Video")),
        item("Canon EOS R6 Mark III Mirrorless Camera, Body only, with 24-105mm f/4 Lens, EOSR6MK3-KIT", "aw/5006487",
             18899, page=page("Canon EOS R6 Mark III Mirrorless Camera Kit - RF 24-105mm IS STM Lens Bundle")),
        item("Canon EOS R6 Mark II with RF24-105mm F4 L IS USM Lens, EOSR6MK2-KIT", "aw/1088546", 10699,
             page=page("Canon EOS R6 Mark II with RF24-105mm F4 L IS USM Lens")),
        item("Canon EOS 4000D 18MP Wi-fi With 18-55 Lens DC (EOS4000D)", "aw/1077209", 1349,
             page=page("Canon EOS 4000D With 18-55 Lens DC")),
        item("Canon EOS R8 Full-Frame Mirrorless Camera, Body Only, LP17 Battery", "aw/5005508", 4699,
             page=page("Canon EOS R8 Body Only")),
        item("Canon EOS R50 V Mirrorless Camera with RF-S 14-30mm F4-6.3 IS STM PZ Lens", "aw/5005618", 3799,
             page=page("Canon EOS R50 V Mirrorless Camera - 24.2MP", "RF-S 14-30mm f/4.5-6.3 IS STM PZ Lens")),
    ],
}
rows, review, unmatched = build(ours, comps, "t")
row = {r[5]: dict(zip(HEADERS, r)) for r in rows}
queued = {(r[7], r[1]) for r in review}

# 1 + 2: contradicting pages are left empty and queued
assert row["amt/v1"]["AbdulWahed Link"] == "" and ("aw/5006327", "Review") in queued
assert row["amt/r6m3"]["AbdulWahed Link"] == "" and ("aw/5006487", "Review") in queued
# 3: Jarir states no version, so neither R6 II row takes it
assert row["amt/r6m2-f4"]["Jarir Link"] == row["amt/r6m2-stm"]["Jarir Link"] == ""
assert row["amt/r6m2-f4"]["AbdulWahed Link"] == "aw/1088546"
assert row["amt/r6m2-stm"]["AbdulWahed Link"] == ""
# duplicates merged, keeping the priced listing
assert len(rows) == 7 and "amt/4000d-a" in row and "amt/4000d-b" in row["amt/4000d-a"]["Other Our Links"]
assert "amt/r8-a" in row and "amt/r8-b" in row["amt/r8-a"]["Other Our Links"]
assert row["amt/4000d-a"]["AbdulWahed Link"] == "aw/1077209"
# R50 V: lens confirmed from the page text although the headline omits it
assert row["amt/r50v"]["AbdulWahed Link"] == "aw/5005618"
# no page = no acceptance
comps["AbdulWahed"][-1]["page"] = None
assert {r[5]: r for r in build(ours, comps, "t")[0]}["amt/r50v"][11] == ""
# validation catches a shared link and a model or lens mismatch
a, b = parse("Canon EOS R8 Body"), parse("Canon EOS R50 Body")
c = {"name": "Canon EOS R8 Body", "url": "x"}
assert set(validate([(1, "Jarir", a, c), (2, "Jarir", b, c)])) == {(1, "Jarir"), (2, "Jarir")}
assert validate([(1, "Jarir", parse("Canon EOS R8 RF 24-50mm"), c)])
# the headline is read from the page, never the URL
assert page_evidence("<title>V10 page</title><h1>Canon PowerShot V10</h1>")["headline"].startswith("Canon PowerShot V10")
assert page_evidence("<div>blocked</div>") is None
print("all audit tests passed")
