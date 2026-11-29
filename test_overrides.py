"""Edge cases for lens-from-headline, repeated lenses and the hand-checked lists in overrides.py."""
from matcher import parse
from verify import check_page, might_match, validate
from main import build, sheet_rows, their_only, HEADERS, SHEET_HEADERS
import overrides as O
def v(ours, name, head=None, body=""):
    c = {"name": name, "url": "u", "page": None if head is None else {"headline": head, "body": body}}
    return check_page(parse(ours), c)[0] if might_match(parse(ours), c) else "filtered"
K = "Canon EOS 250D with EF-S 18-55mm f/4-5.6 IS STM Lens"
N = "Canon EOS 250D DSLR Camera 24 MP (EOS250D)"
cases = [
 ("lens from headline", v(K, N, "Canon EOS 250D with EF-S 18-55mm IS STM Lens"), "match"),
 ("headline shows no lens", v(K, N, N), "skip"),
 ("page unreadable", v(K, N), "review"),
 ("name says body", v(K, "Canon EOS 250D Body Only", "Canon EOS 250D 18-55mm IS STM"), "filtered"),
 ("headline DC III vs ours IS", v(K, N, "Canon EOS 250D 18-55mm DC III"), "no"),
 ("headline twin kit", v(K, N, "Canon EOS 250D 18-55mm IS STM + 75-300mm"), "review"),
 ("headline other model", v(K, N, "Canon EOS 2000D 18-55mm IS"), "review"),
 ("name IS, headline DC", v(K, "Canon EOS 250D 18-55 IS", "Canon EOS 250D 18-55mm DC III"), "review"),
 ("body row, page shows lens", v("Canon EOS 250D Body", N, "Canon EOS 250D 18-55mm IS STM"), "review"),
 ("III DC with mm glued", str(parse("EOS 250D EF-S 18-55mm f/3.5-5.6 III DC")["is"]), "False"),
 ("118-55 not 18-55", str(parse("Canon EOS 250D 118-55 DC")["is"]), "None"),
 ("repeated lens one entry", str(len(parse("Canon EOS RP RF 24-105mm F4-7.1 IS STM (EOSRP-24-105)")["lenses"])), "1"),
 ("conflicting repeat kept", str(len(parse("Canon EOS R6 24-105mm f/4 L 24-105mm f/4-7.1")["lenses"])), "2"),
 ("twin lens kept", str(len(parse("Canon EOS 250D 18-55 75-300")["lenses"])), "2"),
]
bad = 0
for n, got, want in cases:
    bad += got != want; print("OK " if got == want else "BAD", n, got, want)
# overrides: pin never beats a real conflict, hold always wins, pin needs a readable page
def run(our_url, our_name, store, name, url, page):
    rows, review, _ = build([{"name": our_name, "url": our_url, "price": 1, "stock": "In stock"}],
        {"Jarir": [], "AbdulWahed": [], store: [{"name": name, "url": url, "price": 1, "stock": "In stock", "page": page}]}, "t")
    return dict(zip(HEADERS, rows[0]))[f"{store} Link"]
r5 = O.AMT + "canon-eos-r5-mark-ii-mirrorless-camera-with-24-105mm-f-4-lens.html"
ju = O.JARIR + "canon-eos-r5ii-dslr-camera-651522.html"
ok = "Canon EOS R5 (Mark II) Camera with 24 - 105 mm Lens"
P = lambda h: {"headline": h, "body": ""}
for n, got, want in [
 ("pin accepts", run(r5, "Canon EOS R5 Mark II 24-105mm f/4", "Jarir", ok, ju, P(ok)), ju),
 ("pin needs page", run(r5, "Canon EOS R5 Mark II 24-105mm f/4", "Jarir", ok, ju, None), ""),
 ("pin loses to model change", run(r5, "Canon EOS R5 Mark II 24-105mm f/4", "Jarir", "Canon EOS R6 Mark II 24-105mm", ju, P("x")), ""),
 ("pin loses to aperture change", run(r5, "Canon EOS R5 Mark II 24-105mm f/4", "Jarir", ok + " f/4-7.1 IS STM", ju, P(ok)), ""),
 ("pin only for its row", run("amt/x", "Canon EOS R5 Mark II 24-105mm f/4", "Jarir", ok, ju, P(ok)), ""),
 ("hold beats a clean title", run("amt/x", "Canon EOS R6 Mark II 24-105mm f/4", "Jarir",
        "Canon EOS R6II 24-105mm f/4", O.JARIR + "canon-eos-r6-dslr-camera-635892.html", P("Canon EOS R6II 24-105mm f/4")), "")]:
    bad += got != want; print("OK " if got == want else "BAD", n, repr(got.split('/')[-1]))
# validation checks the headline when the listing name has no lens
c = {"name": N, "url": "x", "page": {"headline": "Canon EOS 250D 18-55mm IS STM", "body": ""}}
bad += bool(validate([(1, "AbdulWahed", parse(K), c)]))
bad += not validate([(1, "AbdulWahed", parse(K), {**c, "page": {"headline": N, "body": ""}})])
# sheet layout: product + price, availability, link per company, values in the right columns
r, _, _ = build([{"name": "Canon EOS R8 Body", "url": "a", "price": 5, "stock": "In stock"}],
    {"Jarir": [{"name": "Canon EOS R8 Body", "url": "j", "price": 6, "stock": "Out of stock",
                "page": {"headline": "Canon EOS R8 Body", "body": ""}}], "AbdulWahed": []}, "t")
line = dict(zip(SHEET_HEADERS, sheet_rows(r)[0]))
bad += len(SHEET_HEADERS) != 10 or len(sheet_rows(r)[0]) != 10
bad += line != {"Product": "Canon EOS R8 Body", "AMT Price": 5, "AMT Availability": "In stock", "AMT Link": "a",
    "Jarir Price": 6, "Jarir Availability": "Out of stock", "Jarir Link": "j",
    "AbdulWahed Price": "", "AbdulWahed Availability": "", "AbdulWahed Link": ""}
# cinema lenses are not cameras; cinema cameras still are
bad += parse("Canon CN-R 50mm T1.3 L F Cinema Prime Lens Canon RF, CN-R50") is not None
bad += parse("Canon EOS R5 C Full-Frame Mirrorless Cinema Camera") is None
# competitor-only section
def L(name, url): return {"name": name, "price": 9, "stock": "In stock", "url": url, "page": {"headline": name, "body": ""}}
mine = [{"name": "Canon EOS R8 Body", "url": "a", "price": 5, "stock": "In stock"}]
comps = {"Jarir": [L("Canon EOS R8 Body Only", "j-own"), L("Canon PowerShot V10 Black", "j-v10"),
                   L("Canon EOS 850D Body", "j-850"), L("Canon EOS R100 Bundle RF18-45mm", "j-bun")],
         "AbdulWahed": [L("Canon EOS R8 Body", "a-second"), L("Canon EOS 850D Body Only", "a-850"),
                        L("Canon EOS R100 Bundle RF18-45mm", "a-bun")]}
_, _, un = build(mine, comps, "t")
got = [dict(zip(SHEET_HEADERS, r)) for r in their_only(mine, comps, un)]
links = sorted((g["Jarir Link"], g["AbdulWahed Link"]) for g in got)
bad += links != sorted([("j-v10", ""), ("j-850", "a-850"), ("j-bun", ""), ("", "a-bun")])
bad += any(g["AMT Price"] or g["AMT Link"] for g in got)
assert not bad, f"{bad} failures: {links}"
print("all override tests passed")
