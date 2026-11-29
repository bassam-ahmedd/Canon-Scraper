"""Facts checked by hand on the live product pages (Chrome, 2026-11-29). Edit when a store fixes its page."""

AMT = "https://ksa.amt.tv/"
JARIR = "https://www.jarir.com/sa-en/"
AW = "https://www.abdulwahed.com/en/product/"

# Our listings whose title omits the lens version but whose product page states it.
OUR_LENS = {
    AMT + "canon-eos-rp-rf24-105.html": {"24-105": "4-7.1"},
}

# Pairs proven by photo or specs where the store's title or headline is missing or wrong.
# Keys end of the store URL: Jarir page name, or AbdulWahed product number.
CONFIRMED = {
    (AMT + "canon-eos-r5-mark-ii-mirrorless-camera-with-24-105mm-f-4-lens.html", "canon-eos-r5ii-dslr-camera-651522.html"):
        "Jarir photo: lens reads F4 L IS USM",
    (AMT + "canon-powershot-v1-digital-camera.html", "-p-5006327"):
        "AbdulWahed photo and specs show V1; headline wrongly says V10",
    (AMT + "canon-eos-r6-mark-iii-with-rf-24-105-f4-l-is-usm.html", "-p-5006487"):
        "AbdulWahed photo: lens reads F4 L IS USM; headline wrongly says IS STM",
    (AMT + "canon-eos-rp-rf24-105.html", "canon-eos-rp-dslr-camera-589158.html"):
        "Jarir photo: lens reads F4-7.1 IS STM",
}

# Never accept these until the page is fixed. Our URL None = every row.
HOLD = {
    (None, "canon-eos-r6-dslr-camera-635892.html"):
        "Jarir page conflicts: title says R6II, photos show the original R6, main photo lens reads F4-7.1, "
        "price fits the R6 II f/4 kit. Ask Jarir",
    (AMT + "canon-eos-250d-dslr-camera-with-ef-s-18-55mm-f-3-5-5-6-iii-dc-lens-black.html",
     "canon-eos250d-dslr-camera-531097.html"):
        "Our page conflicts: title says III DC, text says IS STM, photo shows a stabilised lens",
    (AMT + "canon-eos-r50-bk-body-eu26.html", "canon-eos-r50-dslr-camera-683300.html"):
        "Our page shows an R50 V photo and description; Jarir shows a standard R50",
    (AMT + "canon-eos-r50-v-rf-s14-30mm-pz-content-creator-5ghz.html", "canon-eos-r50v-creater-kit-dslr-camera-670092.html"):
        "Same kit contents not proven: Jarir photos show a grip; our page shows camera and lens only; "
        "neither page lists the box",
    (AMT + "canon-powershot-g7-x-mark-iii-bl-vlogger-kit.html", "canon-g7x-mkiii-digital-still-cameras-561719.html"):
        "Same kit contents not proven: our photo shows a 64GB card; Jarir lists no contents and offers a 32GB gift card",
}

# Links that stay filled but carry a note in the run log.
NOTES = {
    (AMT + "canon-powershot-v1-vlogger-kit.html", "canon-powershot-v1-kit-digital-still-cameras-661665.html"):
        "main items match Jarir photo; Jarir has no full list; our main photo looks like a V10",
}


def lookup(table, our_urls, url):
    """Value for this pair. our_urls: every AMT link merged into the row."""
    for (ours, end), value in table.items():
        if url.endswith(end) and (ours is None or ours in our_urls):
            return value
    return None
