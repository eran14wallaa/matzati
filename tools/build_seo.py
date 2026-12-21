#!/usr/bin/env python3
"""בונה דפי חיפוש לגוגל מתוך index.html: דף לכל מוצר, דפי אוספים, sitemap.xml ו-robots.txt.
הסקריפט רק קורא את index.html ולא משנה אותו, כך שאפשר להריץ אותו אחרי כל עדכון יומי.
הרצה: python3 tools/build_seo.py [תיקיית האתר]   (ברירת מחדל: תיקיית המאגר)
"""
import html, os, re, sys, datetime

SITE = "https://matzatilabait.com"
# אפשר להעביר תיקיית אתר אחרת כארגומנט (כך עושה הפעולה האוטומטית בגיטהאב)
ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "p")

def text(s):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))).strip()

def parse(src):
    items = []
    for m in re.finditer(r'<a class="(item|feat)"[^>]*data-pid="([^"]+)"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', src, re.S):
        kind, pid, href, body = m.groups()
        if "aliexpress" not in href:
            continue
        name = re.search(r"<h[23]>(.*?)</h[23]>", body, re.S)
        img = re.search(r'<img src="([^"]+)"', body)
        one = re.search(r'<p class="one">(.*?)</p>', body, re.S) or re.search(r"</h2><p>(.*?)</p>", body, re.S)
        rating = re.search(r"★</i>\s*([\d.]+)", body) or re.search(r"★\s*([\d.]+)", body)
        orders = re.search(r'<span class="o">(.*?)</span>', body, re.S)
        price = re.search(r"החל מ-</small>.*?(\d[\d,]*)", body, re.S)
        rev = re.search(r'<p class="rev">(.*?)<span>(.*?)</span>', body, re.S)
        seen = re.search(r'<span class="seen">(.*?)</span>', body)
        if not name:
            continue
        items.append(dict(
            pid=pid, href=href, name=text(name.group(1)),
            img=img.group(1) if img else "", one=text(one.group(1)) if one else "",
            rating=rating.group(1) if rating else "", orders=text(orders.group(1)) if orders else "",
            price=int(price.group(1).replace(",", "")) if price else None,
            rev=text(rev.group(1)) if rev else "", revby=text(rev.group(2)) if rev else "",
            seen=text(seen.group(1)) if seen else ""))
    seen_ids, out = set(), []
    for it in items:  # מוצר שמופיע גם כ"בחירת השבוע" נספר פעם אחת
        if it["pid"] not in seen_ids:
            seen_ids.add(it["pid"]); out.append(it)
    return out

CSS = """:root{--paper:#FAF6EE;--card:#FFFDF8;--tomato:#B9684E;--teal:#4A7268;--ink:#3B342C;--shade:#D9CDB8;--mint:#DCE8DE;--muted:#6b6458}
*{box-sizing:border-box}body{margin:0;background:#EFE8DA;color:var(--ink);font-family:Assistant,Arial,sans-serif;font-size:17px;line-height:1.55}
a{color:inherit}.sheet{max-width:560px;margin:0 auto;background:var(--paper);min-height:100vh;padding:18px}
h1,h2,.btn{font-family:"Secular One",Assistant,Arial,sans-serif;font-weight:400}h1{font-size:32px;line-height:1.15;margin:14px 0 8px}
.home{font-weight:800;text-decoration:none}.card{background:var(--card);border:2px solid var(--ink);border-radius:12px;padding:14px;box-shadow:-4px 4px 0 var(--shade);margin:14px 0}
img{max-width:100%;height:auto;border-radius:10px;border:1.5px solid var(--ink);display:block}
.facts{font-weight:700}.price{font-size:22px;font-weight:800}.rev{background:var(--mint);border-radius:10px;padding:8px 12px;font-weight:600}
.rev small{display:block;color:var(--muted)}.btn{display:block;text-align:center;background:var(--tomato);color:var(--card);border:2px solid var(--ink);border-radius:10px;padding:12px;font-size:20px;text-decoration:none;box-shadow:-3px 3px 0 var(--shade)}
.list a{display:grid;grid-template-columns:96px 1fr;gap:12px;text-decoration:none;margin:12px 0}.list img{width:96px;height:96px;object-fit:cover}
.note{font-size:14px;color:var(--muted)}"""

def page(title, desc, path, body, image=""):
    og = f'<meta property="og:image" content="{SITE}/{image}">' if image else ""
    return f"""<!doctype html>
<html lang="he" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{SITE}/{path}">
<meta property="og:title" content="{html.escape(title)}"><meta property="og:locale" content="he_IL">{og}
<link rel="icon" href="../logo.jpg">
<link href="https://fonts.googleapis.com/css2?family=Assistant:wght@600;700;800&family=Secular+One&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body><div class="sheet">
<a class="home" href="../">← מצאתי לבית: כל המוצרים</a>
{body}
<p class="note">פרסומת: הקישורים כאן הם קישורי שותפים, ואלי אקספרס משלמת לנו עמלה על קנייה דרכם. המחיר שלכם לא משתנה. את המוצרים לא בדקנו בעצמנו; הדירוג, ההזמנות והמחיר מועתקים מדף המוצר, והמחיר שקובע הוא זה שבדף המוצר.</p>
</div></body></html>
"""

def product_page(it):
    price = f'<p class="price">החל מ-{it["price"]} ₪</p>' if it["price"] else ""
    facts = " · ".join(x for x in [f'★ {it["rating"]}' if it["rating"] else "", it["orders"]] if x)
    rev = f'<p class="rev">{html.escape(it["rev"])}<small>{html.escape(it["revby"])}</small></p>' if it["rev"] else ""
    img = f'<img src="../{it["img"]}" alt="{html.escape(it["name"])}" width="480" height="480">' if it["img"] else ""
    body = f"""<h1>{html.escape(it['name'])} מאלי אקספרס</h1>
<div class="card">{img}
<p>{html.escape(it['one'])}</p>
<p class="facts">{html.escape(facts)}</p>{price}{rev}
<a class="btn" href="{it['href']}" target="_blank" rel="sponsored nofollow noopener">לדף המוצר באלי אקספרס ←</a></div>"""
    desc = f'{it["name"]} מאלי אקספרס: {it["one"]} {facts}'.strip()[:155]
    return page(f'{it["name"]} מאלי אקספרס · מצאתי לבית', desc, f'p/{it["pid"]}.html', body, it["img"])

KITCHEN = re.compile(r"מטבח|כיור|ברז|ספוג|קערה|סירים|מחבת|גבינה|ירקות|תבנית|תנור|אוכל|שיש|קנקן|מסננת|קפה|ספל|כוס|בקבוק|יין|לחם|מגש|אורז|דגנים|בלנדר|קרח|מכסה|קוצץ|כפות")
NOT_KITCHEN = re.compile(r"שיניים|אמבטיה|מקלחת|אסלה|ארון|חלון")
COLLECTIONS = [
    ("kitchen", "מוצרים שימושיים למטבח מאלי אקספרס", "מוצרים קטנים ושימושיים למטבח מאלי אקספרס, עם מחיר, דירוג וכמה הזמינו אותם.", lambda it: KITCHEN.search(it["name"] + " " + it["one"]) and not NOT_KITCHEN.search(it["name"])),
    ("under-20", "מוצרים לבית מאלי אקספרס עד 20 ₪", "מוצרים לבית ולמטבח מאלי אקספרס שמתחילים מ-20 ₪ ומטה, עם דירוג וכמה הזמינו אותם.", lambda it: it["price"] is not None and it["price"] <= 20),
    ("under-50", "מוצרים לבית מאלי אקספרס עד 50 ₪", "מוצרים לבית ולמטבח מאלי אקספרס שמתחילים מ-50 ₪ ומטה, עם דירוג וכמה הזמינו אותם.", lambda it: it["price"] is not None and it["price"] <= 50),
]

def collection_page(slug, title, desc, items):
    rows = "".join(
        f'<a href="{it["pid"]}.html"><img src="../{it["img"]}" alt="" width="96" height="96" loading="lazy">'
        f'<span><b>{html.escape(it["name"])}</b><br>{html.escape(it["one"])}'
        + (f'<br><b>החל מ-{it["price"]} ₪</b>' if it["price"] else "") + "</span></a>" for it in items)
    body = f'<h1>{html.escape(title)}</h1><p>{html.escape(desc)} עודכן ב-{datetime.date.today():%d.%m.%Y}.</p><div class="list">{rows}</div>'
    return page(f"{title} · מצאתי לבית", desc, f"p/{slug}.html", body)

def main():
    src = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    items = parse(src)
    if not items:
        sys.exit("לא נמצאו מוצרים ב-index.html")
    os.makedirs(OUT, exist_ok=True)
    keep = set()
    for it in items:
        fn = f'{it["pid"]}.html'; keep.add(fn)
        open(os.path.join(OUT, fn), "w", encoding="utf-8").write(product_page(it))
    urls = [f"{SITE}/"] + [f'{SITE}/p/{it["pid"]}.html' for it in items]
    for slug, title, desc, pred in COLLECTIONS:
        sel = [it for it in items if pred(it)]
        if len(sel) >= 3:
            fn = f"{slug}.html"; keep.add(fn)
            open(os.path.join(OUT, fn), "w", encoding="utf-8").write(collection_page(slug, title, desc, sel))
            urls.append(f"{SITE}/p/{fn}")
    for fn in os.listdir(OUT):  # מוצר שירד מהדוכן יורד גם מדפי החיפוש
        if fn.endswith(".html") and fn not in keep:
            os.remove(os.path.join(OUT, fn))
    today = datetime.date.today().isoformat()
    sm = "".join(f"<url><loc>{u}</loc><lastmod>{today}</lastmod></url>" for u in urls)
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n')
    open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8").write(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    print(f"{len(items)} דפי מוצר, {len(keep) - len(items)} דפי אוספים, {len(urls)} כתובות במפת האתר")

if __name__ == "__main__":
    main()
