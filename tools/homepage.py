"""Turns the built portfolio page into the new homepage: a drawn front page, trending
concepts, the live map, recent shoots and the full portfolio below, plus about.html.
Called from build.py after index.html is assembled. Fragments live in home/home.html."""
import json, os, re, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / 'tools')); import sydney_map

def cut(s, start, end, repl='', keep_end=True):
    a = s.index(start); b = s.index(end, a)
    return s[:a] + repl + (s[b:] if keep_end else s[b + len(end):])

def cut_div(s, start):
    a = s.index(start); depth = 0
    for m in re.finditer(r'<div\b|</div>', s[a:]):
        depth += 1 if m.group(0) == '<div' else -1
        if depth == 0: return s[:a] + s[a + m.end():]
    raise ValueError(start)

def apply(html):
    src = html
    ALB = json.load(open(R / 'albums.json'))
    frag = (R / 'home/home.html').read_text()
    def part(name):
        a = frag.index('<!--' + name + '-->') + len(name) + 7
        b = frag.index('<!--', a)
        return frag[a:b]
    BAR, HOME, BOOK, FOOT = part('BAR'), part('HOME'), part('BOOK'), part('FOOT')
    # ---------- trending rows ----------
    S = json.load(open(R / 'home/season.json'))
    SITE_INFO = json.load(open(R / 'home/site.json'))
    REVIEWS = json.load(open(R / 'home/reviews.json'))
    ROWS = [(r['art'], r['album'], r['alt'], f'{i + 1:02d}', r['title'], r['where'], r['text'], r['status'],
             'hot' if r.get('hot') else ('soft' if r.get('soft') else ''), r['when'], r['caption'], r['tilt'], r.get('price', SITE_INFO['price_from'])) for i, r in enumerate(S['trending'])]
    NROWS = f'{len(ROWS):02d}'
    rows = ''
    for art, slug, alt, n, t, where, txt, tag, soft, when, cap, tilt, price in ROWS:
        rows += f'''      <article class="n-row">
            <div class="n-row__pair">
              <figure class="n-pol" style="--tilt:{tilt};margin:0" data-open="{slug}"><img src="assets/home/{slug}.jpg" alt="{alt}" loading="lazy"><figcaption>{cap}</figcaption></figure>
              <div class="n-art" data-art="{art}" role="img" aria-label="{t}, drawn as moving shapes"></div>
            </div>
            <div class="n-row__meta"><span class="n-mono n">{n} / {NROWS}</span><h3>{t}</h3><span class="n-mono where">{where}</span><p>{txt}</p>
              <dl class="n-mono"><div><dt>Status</dt><dd><span class="n-tag {soft}"><i></i>{tag}</span></dd></div><div><dt>When</dt><dd>{when}</dd></div><div><dt>Price</dt><dd>{price}</dd></div></dl>
              <a class="n-go" href="https://ig.me/m/hoquocphoto" target="_blank" rel="noopener">Book this concept →</a></div>
          </article>
    '''
    HOME = HOME.replace('@@ROWS@@', rows)
    BOOK = (BOOK.replace('@@PRICE@@', SITE_INFO['price_from']).replace('@@PRICENOTE@@', SITE_INFO['price_note'])
            .replace('@@PHONE@@', SITE_INFO['phone']).replace('@@MAIL@@', SITE_INFO.get('email', ''))
            .replace('@@MAILBTN@@', '<button type="button" data-via="mail">Email</button>' if SITE_INFO.get('email') else ''))
    if not REVIEWS and os.environ.get('HQ_PREVIEW'):   # the preview shows clearly marked samples so the layout can be judged
        REVIEWS = json.load(open(R / 'home/reviews.sample.json'))
    rv = reviews_html(REVIEWS, SITE_INFO, ALB) if REVIEWS else ''
    BOOK = BOOK.replace('@@REVIEWS@@', rv)
    HOME = HOME.replace('@@META@@', ''.join(f'<span>{t}</span>' for t in S['hero_meta']))
    tick = ''.join(f'<span>{t}</span>' for t in S['ticker'])
    HOME = HOME.replace('@@TICKER@@', tick + tick.replace('<span>', '<span aria-hidden="true">'))
    HOME = HOME.replace('id="trending"', f'id="trending" data-tx-sub="{S["trending_card"]}"', 1)

    # ---------- places: the portfolio map, with hot spots ----------
    m = sydney_map.render(ALB)
    spot = {k: (x, y) for k, name, area, (x, y), *_ in sydney_map.SPOTS}
    HOT = [(h['spot'], h['label'], h['color'], h['w'], h['dx'], h['dy']) for h in S['map_badges']]
    badges = ''
    for key, label, col, w, dx, dy in HOT:
        x, y = spot[key]
        badges += (f'<g class="m-hot" transform="translate({x} {y})" pointer-events="none"><circle class="hot-ring" r="11" fill="none" stroke="{col}" stroke-width="2"/>'
                   f'<g class="hot-pill"><g transform="translate({dx} {dy})"><rect x="{-w/2}" y="-10" width="{w}" height="19" rx="9.5" fill="{col}"/>'
                   f'<text y="3.2" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="8.5" font-weight="500" letter-spacing="1.2" fill="#fff">{label}</text></g></g></g>')
    i = m.index('class="m-spots"'); j = m.index('</svg>', i)
    m = m[:j] + badges + m[j:]
    m = m.replace('<p class="sydmap__k">Where I shoot</p>', '<p class="sydmap__k">Live map · Sydney</p>')
    HOME = HOME.replace('@@MAP@@', m)

    # ---------- contact-sheet strip ----------
    st = '<svg viewBox="0 0 3000 34" preserveAspectRatio="none">'
    for x in range(0, 3000, 20): st += f'<rect x="{x+5}" y="4" width="10" height="4" rx="1" fill="#1f2326" opacity=".55"/><rect x="{x+5}" y="26" width="10" height="4" rx="1" fill="#1f2326" opacity=".55"/>'
    for x in range(0, 3000, 150):
        k = (x // 150) % 8 + 1
        st += f'<text x="{x+12}" y="21" font-family="JetBrains Mono, monospace" font-size="9" letter-spacing="1.5" fill="#6a665e">▸ {k:02d}A  HQ-26  ISO 400</text>'
    st += '</svg>'
    HOME = HOME.replace('@@STRIP@@', st)

    REC = [('prewedding-mrs-macquarie', 'Pre-wedding at Mrs Macquarie\'s Chair', 'Weddings', 22), ('prewedding-gerringong', 'Pre-wedding on the coast', 'Gerringong', 7),
           ('tours-wildflowers', 'A family day in the wildflowers', 'Events', 10), ('grad-macquarie-2', 'Caps up over the lake', 'Macquarie University', 18),
           ('grad-usyd-7', 'The Quad on film', 'The University of Sydney', 18), ('grad-icms-1', 'Arches above Manly', 'ICMS', 15),
           ('p-newtown', 'Newtown mornings', 'AP Bakery, Newtown', 6), ('p-couple-camperdown', 'Bougainvillea in Camperdown', 'Portraits', 6)]
    rec = ''
    for i2, (slug, t, sub, cnt) in enumerate(REC, 1):
        rec += (f'        <a class="n-shot" href="#album-{slug}" data-open="{slug}"><div class="n-shot__img"><img src="assets/home/{slug}.jpg" alt="{t}" loading="lazy"></div>'
                f'<svg class="n-shot__mark" viewBox="0 0 100 125" preserveAspectRatio="none" aria-hidden="true"><ellipse cx="50" cy="62.5" rx="49" ry="61" vector-effect="non-scaling-stroke" transform="rotate(-2 50 62)"/></svg>'
                f'<div class="n-shot__cap"><span class="n-mono">{i2:02d}A</span><b>{t}</b><small>{sub} · {cnt} photos</small></div></a>\n')
    HOME = HOME.replace('@@RECENT@@', rec)

    # ---------- stitch into the portfolio page ----------
    fonts = ('<link href="https://fonts.googleapis.com/css2?family=Archivo:ital,wdth,wght@0,62..125,300..800;1,62..125,300..800&family=JetBrains+Mono:wght@400;500&family=Patrick+Hand&family=Playfair+Display:ital,wght@0,600;0,700;1,500&display=swap" rel="stylesheet">'
             '<link href="https://fonts.googleapis.com/css2?family=Yellowtail&text=Liko&display=swap" rel="stylesheet">')  # the script face is only ever the word "Liko"
    html = re.sub(r'<link href="https://fonts.googleapis.com/css2[^>]*>', fonts, html, count=1)
    def cut_div(s, start):
        a = s.index(start); i = a; depth = 0
        for m in re.finditer(r'<div\b|</div>', s[a:]):
            depth += 1 if m.group(0) == '<div' else -1
            if depth == 0: return s[:a] + s[a + m.end():]
        raise ValueError(start)
    html = cut_div(html, '<div class="sydmap" data-sydmap>')  # the portraits map; the homepage has its own
    html = re.sub(r'(<link rel="stylesheet" href="assets/css/hq.css[^>]*>)', r'\1\n  <link rel="stylesheet" href="assets/css/home.css">', html, count=1)
    html = cut(html, '<nav class="nav"', '</nav>', BAR, keep_end=False)
    html = cut(html, '<header class="hero" id="top">', '<main class="paper">')
    html = cut(html, '<section class="about"', '<div class="tx"', HOME)
    html = html.replace('<div class="tx" style="--from:#0c0b0a;', '<div class="tx" style="--from:#f1ece3;', 1)
    html = cut(html, '<section class="offer"', '</main>', BOOK + '\n  </main>\n' + FOOT, keep_end=False)
    html = cut(html, '<footer class="footer">', '</footer>', '', keep_end=False)
    html = re.sub(r'\s*<script type="module" src="assets/js/scene.js[^>]*></script>', '', html)
    html = html.replace('<canvas id="gl" aria-hidden="true"></canvas>', '')
    html = html.replace('</body>', '  <script src="assets/js/home.js"></script>\n</body>')
    # the two 3D cameras (and three.js) load only when someone scrolls near them: home.js imports them
    html = re.sub(r'\s*<script type="module" src="assets/js/(?:filmcam3d|polcam3d)\.js[^>]*></script>', '', html)
    html = finish(html)

    # ---------- about page ----------
    about = src[src.index('<section class="about"'):src.index('<div class="tx"')]
    about_html = f'''<!DOCTYPE html>
    <html lang="en">
    <head>
      <meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
      <title>A bit about me · Ho Quoc Photography</title>
      <link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
      <link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
      {fonts}
      <link rel="stylesheet" href="assets/css/site.css"><link rel="stylesheet" href="assets/css/hq.css">
      <style>
        body {{ background: #121110; }}
        .paper .about {{ min-height: 100vh; display: flex; align-items: center; }}
        .back {{ position: fixed; top: 22px; left: 22px; z-index: 10; display: inline-flex; gap: 10px; align-items: center; padding: 12px 18px; border-radius: 999px; background: #f1ece3; color: #1f2326; text-decoration: none; font: 400 11px/1 "JetBrains Mono", monospace; letter-spacing: .14em; text-transform: uppercase; transition: background .25s; }}
        .back:hover {{ background: #fff; }}
      </style>
    </head>
    <body>
      <a class="back" href="index.html">← Back to home</a>
      <main class="paper">
    {about}
      </main>
      <script>document.querySelectorAll('[data-year]').forEach(function (e) {{ e.textContent = new Date().getFullYear(); }});</script>
    </body>
    </html>
    '''


    about_html = about_html.replace('<title>A bit about me · Ho Quoc Photography</title>', '<title>A bit about me · Ho Quoc Photography</title>\n      <meta name="description" content="Ho Quoc (Anh Quoc Ho), a Vietnamese photographer in Sydney: how I shoot graduations, portraits, couples and events.">\n      <meta property="og:title" content="A bit about me · Ho Quoc Photography"><meta property="og:image" content="https://hoquocphoto.github.io/hoquocphoto/assets/og-image.jpg"><meta name="twitter:card" content="summary_large_image">\n      <link rel="canonical" href="https://hoquocphoto.github.io/hoquocphoto/about.html">')
    (R / 'about.html').write_text(about_html)
    write_extras()
    return html

SITE = 'https://hoquocphoto.github.io/hoquocphoto/'
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
       "font-src 'self' https://fonts.gstatic.com; img-src 'self' data: blob:; media-src 'self'; connect-src 'self'; "
       "worker-src 'self' blob:; object-src 'none'; base-uri 'self'; form-action 'self'; frame-src 'none'")

QUOTE_ICON = '<svg class="n-rev__q" viewBox="0 0 64 48" aria-hidden="true"><circle cx="16" cy="32" r="13" fill="none" stroke="currentColor" stroke-width=".8"/><circle cx="46" cy="32" r="13" fill="none" stroke="currentColor" stroke-width=".8"/><path d="M8 34c0-14 8-24 18-28M38 34c0-14 8-24 18-28" fill="none" stroke="currentColor" stroke-width="5" stroke-linecap="round"/></svg>'

def esc(t):
    return str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')

def reviews_html(revs, site, albums):
    by = {a['slug']: a for a in albums}
    def card(r, big=False):
        tag = '<span class="n-rev__sample">Sample · replace with a real review</span>' if r.get('sample') else ''
        return (f'<figure class="n-rev{" n-rev--big" if big else ""}">{tag}{QUOTE_ICON if big else ""}<blockquote>{esc(r["quote"])}</blockquote>'
                f'<figcaption><b>{esc(r["name"])}</b><span class="n-mono">{esc(r.get("shoot", ""))}</span></figcaption></figure>')
    first, rest = revs[0], revs[1:]
    side = ''
    a = by.get(first.get('album', ''))
    if a and a.get('photos'):
        ph = a['photos'][0]; src = ph['src'] if isinstance(ph, dict) else ph
        side = f'<figure class="n-pol n-rev__pol" data-open="{a["slug"]}" style="--tilt:2deg"><img src="{src}" alt="" loading="lazy"><figcaption>{esc(first.get("shoot", "").split("·")[-1].strip())} ♡</figcaption></figure>'
    ask = f'mailto:{site["email"]}?subject=' + 'A%20few%20words%20about%20my%20shoot' if site.get('email') else 'https://ig.me/m/hoquocphoto'
    return (f'<section class="n-wrap n-sec n-reviews" id="reviews" data-nzone>'
            f'<div class="n-head"><span class="n-mono"><svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="8" fill="none" stroke="currentColor" stroke-width=".8"/><circle cx="10" cy="10" r="2.4" fill="#2f4fd0"/></svg>05 — Kind words</span>'
            f'<h2>Kind <b>words</b></h2><p>From the people in the photos: what they wrote after their gallery arrived, in their own words.</p></div>'
            f'<div class="n-revgrid"><div class="n-revfeat">{card(first, True)}{side}</div>'
            + (f'<div class="n-revlist" role="list">{"".join(card(r) for r in rest)}</div>' if rest else '') +
            f'</div><a class="n-revask" href="{ask}"><span>Shot with me? I would love a few words.</span><i aria-hidden="true">→</i></a></section>')

def to_webp(html):
    """Local JPEGs under assets/ are served as WebP: about 45% lighter at the same size and quality."""
    from PIL import Image
    def conv(m):
        rel = m.group(0)
        src = R / rel; dst = src.with_suffix('.webp')
        if not src.exists(): return rel
        if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
            with Image.open(src) as im: im.save(dst, 'WEBP', quality=76, method=6)
        return rel[:-4] + '.webp'
    return re.sub(r'assets/(?:thumbs|home|img)/[A-Za-z0-9_./-]+?\.jpg', conv, html)

def medium_covers(html):
    """Album covers asked the browser for the full 1800px JPEG on big screens; a 1080px WebP looks the same there at a third of the weight."""
    from PIL import Image
    def conv(m):
        slug, nn = m.group(1), m.group(2)
        src = R / f'albums/{slug}/{nn}.jpg'; dst = R / f'assets/thumbs/{slug}/{nn}-m.webp'
        if not src.exists(): return m.group(0)
        if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
            with Image.open(src) as im:
                im.thumbnail((1080, 1620)); dst.parent.mkdir(parents=True, exist_ok=True); im.save(dst, 'WEBP', quality=78, method=6)
        with Image.open(dst) as im: w = im.size[0]
        return f'assets/thumbs/{slug}/{nn}-m.webp {w}w'
    def fix(sm):
        return re.sub(r'albums/([a-z0-9-]+)/(\d+)\.jpg \d+w', conv, sm.group(0))
    return re.sub(r'srcset="[^"]*"', fix, html)

def finish(html):
    from PIL import Image
    import hashlib
    # every local image gets its size, so the page does not jump as photos load
    sizes = {}
    def dims(src):
        if src not in sizes:
            f = R / src.split('?')[0]
            try:
                with Image.open(f) as im: sizes[src] = im.size
            except Exception: sizes[src] = None
        return sizes[src]
    def add(m):
        tag = m.group(0)
        if ' width=' in tag: return tag
        s = re.search(r'src="([^"]+)"', tag)
        d = s and not s.group(1).startswith(('http', 'data:')) and dims(s.group(1))
        return tag[:-1] + f' width="{d[0]}" height="{d[1]}">' if d else tag
    html = re.sub(r'<img\b[^>]*>', add, html)
    html = to_webp(html)
    html = medium_covers(html)
    # new versions of home.css / home.js reach returning visitors straight away
    for f in ('assets/css/home.css', 'assets/js/home.js'):
        v = hashlib.sha1((R / f).read_bytes()).hexdigest()[:8]
        html = html.replace(f'"{f}"', f'"{f}?v={v}"')
    html = html.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n  <meta http-equiv="Content-Security-Policy" content="{CSP}">\n  <meta name="referrer" content="strict-origin-when-cross-origin">', 1)
    return html

def write_extras():
    (R / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n')
    (R / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'  <url><loc>{SITE}</loc><changefreq>weekly</changefreq><priority>1.0</priority></url>\n'
        f'  <url><loc>{SITE}about.html</loc><changefreq>monthly</changefreq><priority>0.6</priority></url>\n</urlset>\n')
    (R / '404.html').write_text('''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Not found · Ho Quoc Photography</title><meta name="robots" content="noindex">
<link rel="icon" href="/hoquocphoto/assets/favicon.svg" type="image/svg+xml">
<style>
  html,body{margin:0;height:100%;background:#f1ece3;color:#1f2326;font:400 16px/1.6 system-ui,sans-serif}
  main{min-height:100%;display:grid;place-items:center;text-align:center;padding:24px;box-sizing:border-box}
  .k{font:500 11px/1 ui-monospace,monospace;letter-spacing:.2em;text-transform:uppercase;color:#6a665e}
  h1{margin:14px 0 10px;font-size:clamp(40px,9vw,84px);line-height:1;letter-spacing:-.04em;font-weight:400}
  h1 b{font-weight:700}
  svg{width:140px;height:auto;margin:0 auto 18px;display:block}
  a{display:inline-block;margin-top:18px;padding:13px 20px;border-radius:999px;background:#1f2326;color:#f1ece3;text-decoration:none;font:500 11px/1 ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase}
  .lens{animation:s 6s linear infinite;transform-origin:70px 46px}@keyframes s{to{transform:rotate(360deg)}}
  @media (prefers-reduced-motion:reduce){.lens{animation:none}}
</style></head>
<body><main><div>
  <svg viewBox="0 0 140 92" aria-hidden="true"><rect x="10" y="20" width="120" height="66" rx="10" fill="none" stroke="#1f2326" stroke-width="2"/><path d="M42 20l8-12h40l8 12" fill="none" stroke="#1f2326" stroke-width="2"/><g class="lens"><circle cx="70" cy="53" r="22" fill="none" stroke="#1f2326" stroke-width="2"/><path d="M70 31v10M92 53H82M70 75V65M48 53h10" stroke="#2f4fd0" stroke-width="2"/></g><circle cx="112" cy="33" r="4" fill="#c0392b"/></svg>
  <p class="k">404 · Out of frame</p>
  <h1>This page<br><b>didn't develop.</b></h1>
  <p>The link may be old, or the album has moved.</p>
  <a href="/hoquocphoto/">Back to the homepage</a>
</div></main></body></html>
''')

