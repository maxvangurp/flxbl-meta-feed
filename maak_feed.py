#!/usr/bin/env python3
"""FLXBL Meta-catalogusfeed NL (Aizy). Haalt flxblyoga.com/nl/products.json op en schrijft feed.csv.
ID = Shopify-variant-ID (gelijk aan de pixel-content_ids), link naar de /nl/-pagina."""
import csv, html, json, re, time, urllib.error, urllib.request

BRON = "https://flxblyoga.com/nl/products.json?limit=250"
SOORT = {"yoga mat": ("Yoga Mat", "yoga mat", "Sporting Goods > Exercise & Fitness > Yoga & Pilates > Yoga & Pilates Mats"),
         "reformer mat": ("Reformer Mat", "reformer mat", "Sporting Goods > Exercise & Fitness > Yoga & Pilates > Yoga & Pilates Mats"),
         "yoga tas": ("Canvas Yogatas", "accessoire", "Sporting Goods > Exercise & Fitness > Yoga & Pilates > Yoga Mat Bags & Straps")}
VELDEN = ["id", "item_group_id", "title", "description", "availability", "condition", "price", "sale_price", "link", "image_link",
          "additional_image_link", "brand", "color", "google_product_category", "product_type",
          "custom_label_0", "custom_label_1", "custom_label_2", "custom_label_3"]

def tekst(h):
    t = html.unescape(re.sub(r"<br\s*/?>|</p>|</li>|</h\d>", "\n", h or ""))
    t = re.sub(r"<[^>]+>", " ", t)
    regels = [re.sub(r"\s+", " ", r).strip() for r in t.split("\n")]
    regels = [r for r in regels if r and not r.upper().startswith("LET OP")]
    return " ".join(regels)[:4900]

FOTO = re.compile(r"^IMG_\d+", re.I)
# Eigen packshots van Kim (WeTransfer 9 dec 2026), vierkant 1200 px op wit, gehost via GitHub Pages
EIGEN_URL = "https://maxvangurp.github.io/flxbl-meta-feed/beelden/"
EIGEN = {("yoga mat", "burgundy"): ["yoga-burgundy-1", "yoga-burgundy-2"], ("yoga mat", "chocolate"): ["yoga-chocolate-1", "yoga-chocolate-2"],
         ("yoga mat", "soft pink"): ["yoga-soft-pink-1", "yoga-soft-pink-2"], ("yoga mat", "stone gray"): ["yoga-stone-gray-1", "yoga-stone-gray-2"],
         ("reformer mat", "burgundy"): ["reformer-burgundy-1"], ("reformer mat", "soft pink"): ["reformer-soft-pink-1"],
         ("reformer mat", "stone gray"): ["reformer-stone-gray-1"], ("accessoire", "sand"): ["tas-sand-1", "tas-sand-2"]}
PACKSHOT = re.compile(r"^flxbl-\d+-(lightweight-)?yoga-mat-(flat|fold|folded|foldable|toplayer)-", re.I)

def main():
    for poging in range(6):
        try:
            req = urllib.request.Request(BRON, headers={"User-Agent": "curl/8.4.0", "Accept": "application/json"})
            data = json.load(urllib.request.urlopen(req, timeout=60)); break
        except urllib.error.HTTPError as e:
            if e.code != 429 or poging == 5: raise
            time.sleep(20 * (poging + 1))
    rijen = []
    for p in data["products"]:
        soort = SOORT.get(p["product_type"].strip().lower())
        if not soort:
            continue
        naam, label, gpc = soort
        # Handle mag "pre-order" houden (oude URL); alleen titel en tekst tellen (9 dec 2026: leverbaar, handle ongewijzigd)
        pre = re.search(r"pre[\s-]?order", p["title"] + " " + (p["body_html"] or ""), re.I) is not None
        beelden = [i["src"] for i in p["images"]]
        # Alleen echte packshots (mat op wit: plat, gevouwen, toplaag); sfeerbeelden en AI-renders niet in de catalogus
        packshots = [b for b in beelden if PACKSHOT.search(b.split("/")[-1])]
        # Echte foto's van Kim (iPhone, IMG_1234) gaan voor AI-renders als er geen packshot is
        fotos = [b for b in beelden if FOTO.search(b.split("/")[-1])]
        if packshots:
            beelden = packshots
        elif fotos:
            beelden = [b.split("?")[0].rsplit(".", 1)[0] + ".heic?width=1080&format=jpg" if b.split("?")[0].lower().endswith(".heic") else b for b in fotos]
        for v in p["variants"]:
            kleur = " ".join(w.capitalize() for w in v["title"].split())
            eigen = EIGEN.get((label, kleur.lower()))
            vb = [EIGEN_URL + n + ".jpg" for n in eigen] + [b for b in beelden if not PACKSHOT.search(b.split("/")[-1].split("?")[0])] if eigen else beelden
            if eigen and not packshots and not fotos:
                vb = [EIGEN_URL + n + ".jpg" for n in eigen]  # geen AI-renders achter de eigen packshots
            prijs, was = float(v["price"]), float(v["compare_at_price"] or 0)
            rijen.append({
                "id": v["id"], "item_group_id": p["id"],
                "title": f"FLXBL {naam} {kleur}" + (" (pre-order)" if pre else ""),
                "description": tekst(p["body_html"]),
                "availability": "preorder" if pre else ("in stock" if v["available"] else "out of stock"),
                "condition": "new",
                "price": f"{(was if was > prijs else prijs):.2f} EUR",
                "sale_price": f"{prijs:.2f} EUR" if was > prijs else "",
                "link": f"https://flxblyoga.com/nl/products/{p['handle']}?variant={v['id']}",
                "image_link": vb[0] if vb else "",
                "additional_image_link": ",".join(vb[1:10]),
                "brand": "FLXBL", "color": kleur, "google_product_category": gpc,
                "product_type": naam, "custom_label_0": label,
                "custom_label_1": "pre-order" if pre else "op voorraad",
                "custom_label_2": "sale" if was > prijs else "geen sale",
                "custom_label_3": "packshot" if (packshots or eigen) else ("foto" if fotos else "sfeerbeeld"),
            })
    with open("feed.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=VELDEN); w.writeheader(); w.writerows(rijen)
    print(len(rijen), "producten")

if __name__ == "__main__":
    main()
