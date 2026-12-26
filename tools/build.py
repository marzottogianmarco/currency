#!/usr/bin/env python3
"""Currency Strength weekly report builder — Gianmarco Marzotto.

Usage:
  python3 build.py weeks/2026-w49.json --out dist \
      [--images img1.png img2.png] [--vip-url URL] [--preview-url URL]

Writes (all single-file HTML, no build tools needed):
  <out>/vip/index.html        full report, Italian   (noindex)
  <out>/vip/en/index.html     full report, English   (noindex)
  <out>/vip/img/...           the week's images, if any
  <out>/preview/index.html    public preview, Italian
  <out>/preview/en/index.html public preview, English
"""
import argparse, datetime as dt, html, json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://gianmarcomarzotto.com"
CHART_JS = "https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"
FONTS = ("https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,300..600;"
         "1,9..144,300..600&family=Instrument+Sans:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap")

RATING_LEVEL = {"strong": 4, "ns": 3, "neutral": 2, "nw": 1, "weak": 0}
RATING_LABEL = {"strong": "Strong", "ns": "N/S", "neutral": "Neutral", "nw": "N/W", "weak": "Weak"}
RATING_FULL = {"strong": "Strong", "ns": "Neutral / Strong", "neutral": "Neutral",
               "nw": "Neutral / Weak", "weak": "Weak"}
CCY_COLOR = {"USD": "#C8A96A", "EUR": "#6F9FD0", "GBP": "#B08AD0", "JPY": "#E6DCC6",
             "CAD": "#E0835A", "AUD": "#5FB3A6", "NZD": "#A3C27A", "CHF": "#D98FA8"}

T = {
 "it": {
  "week": "Settimana", "published": "Pubblicato", "strongest": "La più forte", "weakest": "La più debole",
  "scale": "Scala di forza", "live": "Report settimanale",
  "s1": "Contesto macro", "s2": "Classifica forza valute", "s3": "Dashboard", "s4": "Outlook per valuta",
  "s5": "Agenda economica", "s6": "Watchlist settimanale",
  "s2_title": "Currency Strength Ranking",
  "s2_desc": "Score settimanale aggiornato in base ai nuovi dati e alla reazione del mercato. Scala da −8 a +8.",
  "s3_title": "I numeri della settimana",
  "s4_title": "Il perché di ogni movimento",
  "s4_desc": "Aggiornamento narrativo con focus sulle notizie e sul perché delle mosse di mercato.",
  "s5_title": "Agenda", "s6_title": "Compiti per casa",
  "rank": "#", "currency": "Valuta", "score": "Score", "vs_last": "vs sett. prec.",
  "trend": "Evoluzione dello score", "trend_sub": "Clicca una valuta per isolarla",
  "all": "Tutte", "matrix": "Matrice cross-valutaria", "matrix_sub": "+1 forza · −1 debolezza · riga vs colonna",
  "dist": "Distribuzione rating", "dist_sub": "Valute per fascia", "charts": "Grafici della settimana",
  "unchanged": "invariato", "from": "da", "new": "nuova",
  "time": "Ora CET", "ccy": "Valuta", "event": "Evento", "forecast": "Forecast", "previous": "Prec.",
  "fc_short": "F", "pv_short": "P",
  "high": "Alto impatto", "med": "Medio impatto", "low": "Basso / Holiday", "only_high": "Solo alto impatto",
  "key": "Chiave", "note": "Workshop — Nota del trader",
  "weekdays": ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"],
  "months": ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
             "settembre", "ottobre", "novembre", "dicembre"],
  "months_s": ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"],
  "tagline": "Metodo, non promesse.",
  "legal": "Il trading comporta rischi significativi e può portare alla perdita del capitale investito. "
           "I risultati passati non sono indicativi dei risultati futuri. Questo report ha scopo esclusivamente "
           "educativo e informativo e non costituisce consulenza finanziaria né sollecitazione all'investimento.",
  "lock_title": "Riservato ai membri",
  "lock_text": "Il report completo con analisi, outlook e watchlist è disponibile ogni settimana nella community.",
  "join": "Entra in Trading Multiverse", "join_url": SITE + "/multiverse/",
  "final_title": "Il report completo, ogni <em>settimana</em>.",
  "final_text": "Ogni sabato i membri di Trading Multiverse ricevono il report completo: contesto macro, outlook "
                "per ogni valuta, watchlist con le coppie da seguire e la nota del trader. Qui sopra ne vedi un'anteprima.",
  "coaching": "Coaching 1:1",
  "preview_badge": "Anteprima pubblica",
  "drivers_locked": "Le analisi complete dei driver sono riservate ai membri.",
  "watch_locked_title": "{n} coppie in watchlist",
 },
 "en": {
  "week": "Week", "published": "Published", "strongest": "Strongest", "weakest": "Weakest",
  "scale": "Strength scale", "live": "Weekly report",
  "s1": "Macro context", "s2": "Currency strength ranking", "s3": "Dashboard", "s4": "Outlook by currency",
  "s5": "Economic calendar", "s6": "Weekly watchlist",
  "s2_title": "Currency Strength Ranking",
  "s2_desc": "Weekly score updated on the new data and the market's reaction. Scale from −8 to +8.",
  "s3_title": "The week in numbers",
  "s4_title": "The reason behind every move",
  "s4_desc": "A narrative update focused on the news and on why the market moved.",
  "s5_title": "Calendar", "s6_title": "Homework",
  "rank": "#", "currency": "Currency", "score": "Score", "vs_last": "vs last week",
  "trend": "Score history", "trend_sub": "Click a currency to isolate it",
  "all": "All", "matrix": "Cross-currency matrix", "matrix_sub": "+1 strength · −1 weakness · row vs column",
  "dist": "Rating distribution", "dist_sub": "Currencies per bucket", "charts": "This week's charts",
  "unchanged": "unchanged", "from": "from", "new": "new",
  "time": "Time CET", "ccy": "Currency", "event": "Event", "forecast": "Forecast", "previous": "Prev.",
  "fc_short": "F", "pv_short": "P",
  "high": "High impact", "med": "Medium impact", "low": "Low / Holiday", "only_high": "High impact only",
  "key": "Key", "note": "Workshop — Trader's note",
  "weekdays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
  "months": ["January", "February", "March", "April", "May", "June", "July", "August",
             "September", "October", "November", "December"],
  "months_s": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
  "tagline": "Method, not promises.",
  "legal": "Trading involves significant risk and can result in the loss of invested capital. Past performance "
           "is not indicative of future results. This report is for educational and informational purposes only "
           "and does not constitute financial advice or a solicitation to invest.",
  "lock_title": "Members only",
  "lock_text": "The full report with analysis, outlook and watchlist is shared every week inside the community.",
  "join": "Join the waitlist", "join_url": SITE + "/english-community/",
  "final_title": "The full report, every <em>week</em>.",
  "final_text": "Every Saturday community members get the full report: macro context, an outlook for every "
                "currency, a watchlist of pairs to follow and the trader's note. What you see above is a preview.",
  "coaching": "1:1 Coaching",
  "preview_badge": "Public preview",
  "drivers_locked": "The full driver analysis is for members only.",
  "watch_locked_title": "{n} pairs on the watchlist",
 },
}

e = lambda s: html.escape(str(s), quote=True)


def md(s):
    """Escape, then *x* -> <em>x</em>."""
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", e(s))


def fmt_score(n):
    return f"+{n}" if n > 0 else ("0" if n == 0 else f"−{abs(n)}")


def d(s):
    return dt.date.fromisoformat(s)


def fmt_range(a, b, L):
    t = T[L]
    if L == "it":
        return f"{a.day} {t['months_s'][a.month-1]} – {b.day} {t['months_s'][b.month-1]} {b.year}"
    return f"{t['months_s'][a.month-1]} {a.day} – {t['months_s'][b.month-1]} {b.day}, {b.year}"


def fmt_date(x, L, weekday=True):
    t = T[L]
    if L == "it":
        s = f"{x.day} {t['months'][x.month-1]} {x.year}"
        return (t["weekdays"][x.weekday()] + " " + s) if weekday else s
    s = f"{t['months'][x.month-1]} {x.day}, {x.year}"
    return (t["weekdays"][x.weekday()] + ", " + s) if weekday else s


def dv_bar(score, rating, R=8):
    w = min(abs(score), R) / R * 50
    if score == 0:
        return f'<div class="dv"><i class="bg-{rating}" style="left:calc(50% - 1px);width:2px"></i></div>'
    left = 50 if score > 0 else 50 - w
    return f'<div class="dv"><i class="bg-{rating}" style="left:{left:.2f}%;width:{w:.2f}%"></i></div>'


def chip(rating):
    return f'<span class="chip r-{rating}" title="{RATING_FULL[rating]}">{RATING_LABEL[rating]}</span>'


def delta(cur, prev, L):
    t = T[L]
    if prev is None:
        return '<span class="flat">—</span>'
    if cur > prev:
        return f'<span class="up">▲ {t["from"]} {fmt_score(prev)}</span>'
    if cur < prev:
        return f'<span class="down">▼ {t["from"]} {fmt_score(prev)}</span>'
    return f'<span class="flat">= {t["unchanged"]}</span>'


ICON_LOCK = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">'
             '<rect x="4.5" y="10.5" width="15" height="10" rx="1.5"/><path d="M8 10.5V7a4 4 0 0 1 8 0v3.5"/></svg>')
ICON_ARROW = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">'
              '<path d="M5 12h14M13 6l6 6-6 6"/></svg>')


class Report:
    def __init__(self, data, L, mode, images=None, urls=None):
        self.D, self.L, self.mode = data, L, mode
        self.t = T[L]
        self.images = images or []
        self.urls = urls or {}
        cs = sorted(data["currencies"], key=lambda c: -c["score"])  # stable: ties keep input order
        self.ccys = cs
        h = data.get("history", {})
        self.prev = {}
        if h.get("weeks") and len(h["weeks"]) >= 2:
            for c in cs:
                s = h["scores"].get(c["code"])
                self.prev[c["code"]] = s[-2] if s and len(s) >= 2 else None
        self.R = max(8, max(abs(c["score"]) for c in cs))

    def tx(self, obj):
        return obj[self.L] if isinstance(obj, dict) else obj

    # ---------- pieces ----------
    def head(self):
        D, t, L = self.D, self.t, self.L
        title = f"Currency Strength — {t['week']} {D['week']} / {D['year']} · Gianmarco Marzotto"
        desc = self.tx(D["summary"])
        robots = "noindex,nofollow" if self.mode == "vip" else "index,follow"
        url = self.urls.get(f"{self.mode}_{L}")
        alt_it, alt_en = self.urls.get(f"{self.mode}_it"), self.urls.get(f"{self.mode}_en")
        links = ""
        if url:
            links += f'<link rel="canonical" href="{e(url)}">\n<meta property="og:url" content="{e(url)}">\n'
        if alt_it and alt_en:
            links += (f'<link rel="alternate" hreflang="it" href="{e(alt_it)}">\n'
                      f'<link rel="alternate" hreflang="en" href="{e(alt_en)}">\n')
        return f"""<!DOCTYPE html>
<html lang="{L}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="{robots}">
<meta name="theme-color" content="#12100E">
<meta property="og:type" content="article">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{SITE}/og-image.jpg">
<meta property="og:locale" content="{'it_IT' if L == 'it' else 'en_US'}">
<meta name="twitter:card" content="summary_large_image">
{links}<link rel="icon" href="{SITE}/favicon-32.png">
<link rel="apple-touch-icon" href="{SITE}/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="{FONTS}" rel="stylesheet">
<script>document.documentElement.classList.add('js')</script>
<style>{open(os.path.join(HERE, 'template', 'style.css')).read()}</style>
</head>
<body>
"""

    def header(self):
        D, t, L = self.D, self.t, self.L
        it_href, en_href = ("./", "en/") if L == "it" else ("../", "./")
        cur = lambda x: ' aria-current="page"' if x == L else ""
        cta = ""
        if self.mode == "preview":
            cta = f'<a class="bar-cta" href="{t["join_url"]}">{e(t["join"])}</a>'
        return f"""<header class="bar"><div class="bar-inner">
<a class="mark" href="{SITE}/">GIANMARCO <span>MARZOTTO</span></a>
<div class="bar-mid">Currency Strength · <b>W{D['week']}</b> · {e(fmt_range(d(D['start']), d(D['end']), L))}</div>
<div class="bar-right"><nav class="lang" aria-label="Language"><a href="{it_href}" hreflang="it"{cur('it')}>IT</a><a href="{en_href}" hreflang="en"{cur('en')}>EN</a></nav>{cta}</div>
</div></header>
<main>
"""

    def hero(self):
        D, t, L = self.D, self.t, self.L
        top, bot = self.ccys[0], self.ccys[-1]
        rows = "".join(
            f'<div class="sc-row"><span class="c">{c["code"]}</span>{dv_bar(c["score"], c["rating"], self.R)}'
            f'<span class="s">{fmt_score(c["score"])}</span></div>' for c in self.ccys)
        badge = t["preview_badge"] if self.mode == "preview" else t["live"]
        return f"""<section class="hero"><div class="hero-grid">
<div>
<span class="eyebrow rev">Currency Strength · {t['week']} {D['week']} / {D['year']}</span>
<h1 class="rev">{md(self.tx(D['headline']))}</h1>
<p class="lede rev">{e(self.tx(D['summary']))}</p>
<div class="meta-row rev">
<span class="meta"><b>{e(fmt_range(d(D['start']), d(D['end']), L))}</b></span>
<span class="meta">{t['published']} {e(fmt_date(d(D['published']), L, weekday=False))}</span>
<span class="meta">{e(self.tx(D['key_dates']))}</span>
</div>
</div>
<div class="scale-card rev" aria-label="{e(t['scale'])}">
<div class="sc-top"><span><i class="dot"></i>{e(badge)}</span><span>W{D['week']}</span></div>
<div class="sc-ends">
<div class="sc-end"><div class="k">{t['strongest']}</div><div class="v"><span class="code">{top['code']}</span><span class="num r-{top['rating']}">{fmt_score(top['score'])}</span></div></div>
<div class="sc-end"><div class="k">{t['weakest']}</div><div class="v"><span class="code">{bot['code']}</span><span class="num r-{bot['rating']}">{fmt_score(bot['score'])}</span></div></div>
</div>
<div class="sc-rows">{rows}</div>
</div>
</div></section>
"""

    def sec_open(self, n, label, title, desc=None, alt=False, sid=None):
        dsc = f'<p class="sec-desc rev">{e(desc)}</p>' if desc else ""
        return (f'<section class="blk{" alt" if alt else ""}"{f" id={sid}" if sid else ""}><div class="wrap">'
                f'<div class="sec-head"><div class="sec-label rev"><span class="num">{n:02d}</span>'
                f'<span class="eyebrow">{e(label)}</span></div><h2 class="rev">{md(title)}</h2>{dsc}</div>')

    def lock(self, kind="text", cols=2, n=4, title=None):
        t = self.t
        if kind == "cards":
            cards = "".join('<div class="sk-card"><div class="sk h"></div><div class="sk" style="width:92%"></div>'
                            '<div class="sk" style="width:84%"></div><div class="sk" style="width:60%"></div></div>'
                            for _ in range(n))
            sk = f'<div class="sk-row" style="--cols:{cols}">{cards}</div>'
        else:
            sk = "".join(f'<div class="sk h"></div><div class="sk" style="width:96%"></div><div class="sk" style="width:88%">'
                         f'</div><div class="sk" style="width:72%;margin-bottom:1.8rem"></div>' for _ in range(n))
        return f"""<div class="lock rev"><div class="lock-blur" aria-hidden="true">{sk}</div>
<div class="lock-cta"><div class="lock-box">{ICON_LOCK}<h3>{e(title or t['lock_title'])}</h3><p>{e(t['lock_text'])}</p>
<a class="btn" href="{t['join_url']}">{e(t['join'])}{ICON_ARROW}</a></div></div></div>"""

    def s_macro(self):
        D, t = self.D, self.t
        m = D["macro"]
        lvl = {c["code"]: c["rating"] for c in self.ccys}
        if self.mode == "preview":
            items = "".join(f'<li class="rev"><span class="c">{e(x["ccy"])}</span><span class="t">{e(self.tx(x["title"]))}</span></li>'
                            for x in m["drivers"])
            return (self.sec_open(1, t["s1"], self.tx(m["title"])) +
                    f'<ul class="titles-list">{items}</ul>' + self.lock("text", n=2, title=t["lock_title"]) +
                    "</div></section>")
        rows = ""
        for x in m["drivers"]:
            codes = [c.strip() for c in x["ccy"].replace("·", " ").split() if c.strip()]
            chips = "".join(chip(lvl[c]) for c in codes if c in lvl)
            rows += (f'<article class="drv rev"><div class="drv-code"><span>{e(x["ccy"])}</span>{chips}</div>'
                     f'<div><h3>{e(self.tx(x["title"]))}</h3><p>{e(self.tx(x["body"]))}</p></div></article>')
        return self.sec_open(1, t["s1"], self.tx(m["title"]), self.tx(m["intro"])) + \
            f'<div class="drivers">{rows}</div></div></section>'

    def s_ranking(self):
        t = self.t
        rows = ""
        for i, c in enumerate(self.ccys, 1):
            p = self.prev.get(c["code"])
            dl = delta(c["score"], p, self.L)
            rows += f"""<div class="lad-row rev">
<span class="lad-rank">{i:02d}</span>
<div class="lad-id"><div style="display:flex;align-items:center;gap:.7rem"><span class="code">{c['code']}</span>{chip(c['rating'])}</div><div class="name">{e(self.tx(c['name']))}</div></div>
<div class="lad-bar">{dv_bar(c['score'], c['rating'], self.R)}<p>{e(self.tx(c['short']))}</p></div>
<div class="lad-score">{fmt_score(c['score'])}<span class="dm mono" style="display:none;font-size:.68rem">{dl}</span></div>
<div class="lad-delta">{dl}</div>
</div>"""
        head = (f'<div class="lad-head"><span>{t["rank"]}</span><span>{t["currency"]}</span>'
                f'<span class="scale"><span>−{self.R}</span><span>0</span><span>+{self.R}</span></span>'
                f'<span style="text-align:right">{t["score"]}</span><span style="text-align:right">{t["vs_last"]}</span></div>')
        return self.sec_open(2, t["s2"], t["s2_title"], t["s2_desc"], alt=True, sid="ranking") + \
            f'<div class="ladder">{head}{rows}</div></div></section>'

    def s_dashboard(self):
        t = self.t
        h = self.D.get("history") or {}
        trend = ""
        if h.get("weeks"):
            btns = "".join(f'<button type="button" data-c="{c}" aria-pressed="false"><i style="background:{CCY_COLOR.get(c, "#9C9482")}"></i>{c}</button>'
                           for c in h["scores"])
            wk = h["weeks"]
            trend = f"""<div class="card rev"><div class="card-top"><span class="card-title">{t['trend']} · W{wk[0]} → W{wk[-1]}</span><span class="card-sub">{t['trend_sub']}</span></div>
<div class="ccy-toggles" id="tg"><button type="button" data-c="*" aria-pressed="true">{t['all']}</button>{btns}</div>
<div class="chart-wrap"><canvas id="trend" role="img" aria-label="{e(t['trend'])}"></canvas></div></div>"""
        # matrix
        codes = [c["code"] for c in self.ccys]
        lvl = {c["code"]: RATING_LEVEL[c["rating"]] for c in self.ccys}
        override = self.D.get("matrix") or {}
        mrows = ""
        for r in codes:
            cells = ""
            for col in codes:
                if r == col:
                    cells += '<td class="self">·</td>'
                    continue
                v = override.get(r, {}).get(col)
                if v is None:
                    v = (lvl[r] > lvl[col]) - (lvl[r] < lvl[col])
                cls, txt = ("pos", "+1") if v > 0 else (("neg", "−1") if v < 0 else ("zero", "0"))
                cells += f'<td class="{cls}">{txt}</td>'
            mrows += f'<tr><th class="rl" scope="row">{r}</th>{cells}</tr>'
        matrix = f"""<div class="card rev"><div class="card-top"><span class="card-title">{t['matrix']}</span><span class="card-sub">{t['matrix_sub']}</span></div>
<div class="matrix-wrap"><table class="matrix"><thead><tr><th></th>{''.join(f'<th scope="col">{c}</th>' for c in codes)}</tr></thead><tbody>{mrows}</tbody></table></div></div>"""
        # distribution
        buckets = [r for r in ["strong", "ns", "neutral", "nw", "weak"] if any(c["rating"] == r for c in self.ccys)]
        total = len(self.ccys)
        bar = "".join(f'<i class="bg-{r}" style="flex:{sum(c["rating"] == r for c in self.ccys)}"></i>' for r in buckets)
        items = "".join(
            f'<div class="dist-item">{chip(r)}<span class="ccys">{" · ".join(c["code"] for c in self.ccys if c["rating"] == r)}</span>'
            f'<span class="n">{sum(c["rating"] == r for c in self.ccys)}<span class="mono" style="font-size:.7rem;color:var(--taupe)">/{total}</span></span></div>'
            for r in buckets)
        dist = f"""<div class="card rev"><div class="card-top"><span class="card-title">{t['dist']}</span><span class="card-sub">{t['dist_sub']}</span></div>
<div class="dist-bar">{bar}</div><div class="dist-list">{items}</div></div>"""
        figs = ""
        if self.mode == "vip" and self.images:
            prefix = "img/" if self.L == "it" else "../img/"
            figs = '<div class="figs">' + "".join(
                f'<figure class="fig rev"><a href="{prefix}{e(im["file"])}" target="_blank" rel="noopener">'
                f'<img src="{prefix}{e(im["file"])}" alt="{e(self.tx(im.get("alt", "")))}" loading="lazy"></a>'
                + (f'<figcaption>{e(self.tx(im["caption"]))}</figcaption>' if im.get("caption") else "") + '</figure>'
                for im in self.images) + "</div>"
            figs = f'<div class="card-sub rev" style="margin-bottom:.9rem">{t["charts"]}</div>{figs}'
        return self.sec_open(3, t["s3"], t["s3_title"], sid="dashboard") + \
            f'<div class="stack">{figs}{trend}<div class="grid-2">{matrix}{dist}</div></div></div></section>'

    def s_outlook(self):
        t = self.t
        if self.mode == "preview":
            return self.sec_open(4, t["s4"], t["s4_title"], t["s4_desc"], alt=True) + \
                self.lock("cards", cols=2, n=4) + "</div></section>"
        cards = ""
        for c in self.ccys:
            p = self.prev.get(c["code"])
            ev = f'<span class="pill">{e(self.tx(c["event"]))}</span>' if c.get("event") else ""
            cards += f"""<article class="ol rev">
<div class="ol-head"><div><div class="code">{c['code']}</div><div class="name">{e(self.tx(c['name']))}</div></div>
<div class="right"><span class="sc">{fmt_score(c['score'])}</span>{chip(c['rating'])}</div></div>
<div class="ol-meta">{delta(c['score'], p, self.L)}</div>
<p>{e(self.tx(c['outlook']))}</p>{ev}
<i class="ol-bar bg-{c['rating']}" style="width:{(c['score'] + self.R) / (2 * self.R) * 100:.1f}%"></i>
</article>"""
        return self.sec_open(4, t["s4"], t["s4_title"], t["s4_desc"], alt=True) + \
            f'<div class="outlook">{cards}</div></div></section>'

    def s_calendar(self):
        t, L = self.t, self.L
        cal = self.D["calendar"]
        days = {}
        for ev in cal["events"]:
            days.setdefault(ev["date"], []).append(ev)
        body = ""
        for ds, evs in days.items():
            x = d(ds)
            wd = t["weekdays"][x.weekday()]
            dlabel = f"{x.day} {t['months'][x.month-1]}" if L == "it" else f"{t['months'][x.month-1]} {x.day}"
            rows = ""
            for ev in evs:
                key = ev.get("key")
                imp = ev.get("impact", "med")
                tag = f'<span class="tag">· {t["key"]}</span>' if key else ""
                nofp = " nofp" if not ev.get("forecast") and not ev.get("previous") else ""
                rows += (f'<div class="ev{" key" if key else ""}{nofp}" data-imp="{imp}">'
                         f'<span class="t">{e(ev["time"])}</span>'
                         f'<span class="cc"><i class="imp imp-{imp}"></i>{e(ev["ccy"])}</span>'
                         f'<span class="name">{e(ev["event"])}{tag}</span>'
                         f'<span class="fp"><span class="f"><small>{t["fc_short"]}</small>{e(ev.get("forecast", "—"))}</span>'
                         f'<span class="p"><small>{t["pv_short"]}</small>{e(ev.get("previous", "—"))}</span></span></div>')
            nohigh = "" if any(ev.get("impact") == "high" for ev in evs) else " no-high"
            body += (f'<div class="cal-day{nohigh}"><div class="cal-date"><div class="w">{e(wd)}</div>'
                     f'<div class="d">{e(dlabel)}</div></div><div class="cal-rows">{rows}</div></div>')
        head = (f'<div class="cal-head"><div>{t["s5_title"]}</div><div class="ev"><span class="t">{t["time"]}</span>'
                f'<span class="cc">{t["ccy"]}</span><span class="name">{t["event"]}</span>'
                f'<span class="fp"><span class="f">{t["forecast"]}</span><span class="p">{t["previous"]}</span></span></div></div>')
        tools = (f'<div class="cal-tools rev"><div class="legend"><span><i class="imp imp-high"></i>{t["high"]}</span>'
                 f'<span><i class="imp imp-med"></i>{t["med"]}</span><span><i class="imp imp-low"></i>{t["low"]}</span></div>'
                 f'<button class="toggle" type="button" id="onlyHigh" aria-pressed="false">{t["only_high"]}</button></div>')
        title = f"{t['s5_title']} {fmt_range(d(self.D['start']), d(self.D['end']), L)}"
        return self.sec_open(5, t["s5"], title, self.tx(cal["intro"]), sid="calendar") + tools + \
            f'<div class="cal rev" id="cal">{head}{body}</div></div></section>'

    def s_watch(self):
        t = self.t
        w = self.D["watchlist"]
        if self.mode == "preview":
            return self.sec_open(6, t["s6"], t["s6_title"], alt=True) + \
                self.lock("cards", cols=3, n=3, title=t["watch_locked_title"].format(n=len(w["pairs"])) if w["pairs"] else None) + \
                "</div></section>"
        sc = {c["code"]: c for c in self.ccys}
        cards = ""
        for p in w["pairs"]:
            b, q = p["pair"][:3], p["pair"][3:6]
            vs = ""
            if b in sc and q in sc:
                vs = (f'<div class="vs"><b class="r-{sc[b]["rating"]}">{b} {fmt_score(sc[b]["score"])}</b>'
                      f'<span>vs</span><b class="r-{sc[q]["rating"]}">{q} {fmt_score(sc[q]["score"])}</b></div>')
            cards += (f'<article class="wc rev"><div class="pair">{e(p["pair"])}</div>{vs}'
                      f'<p class="reason">{e(self.tx(p["reason"]))}</p><p class="focus">{e(self.tx(p["focus"]))}</p></article>')
        note = ""
        if w.get("note"):
            note = f'<div class="note rev"><span class="eyebrow">{t["note"]}</span><p>{e(self.tx(w["note"]))}</p></div>'
        return self.sec_open(6, t["s6"], t["s6_title"], self.tx(w.get("intro", "")) or None, alt=True) + \
            (f'<div class="watch">{cards}</div>' if cards else "") + f'{note}</div></section>'

    def s_final(self):
        if self.mode != "preview":
            return ""
        t = self.t
        return f"""<section class="blk"><div class="wrap"><div class="final rev">
<div><h2>{t['final_title']}</h2><p>{e(t['final_text'])}</p></div>
<div class="acts"><a class="btn" href="{t['join_url']}">{e(t['join'])}{ICON_ARROW}</a>
<a class="btn ghost" href="{SITE}/coaching/">{e(t['coaching'])}</a></div>
</div></div></section>"""

    def footer(self):
        t, D = self.t, self.D
        return f"""</main>
<footer><div class="wrap">
<div class="foot-grid">
<div class="col"><a class="mark" href="{SITE}/" style="font-size:.78rem;color:var(--bone)">GIANMARCO <span style="color:var(--brass)">MARZOTTO</span></a><p class="tagline">{e(t['tagline'])}</p></div>
<div class="col"><a href="https://www.instagram.com/gianmarcomarzotto/" target="_blank" rel="noopener">Instagram</a><a href="https://www.youtube.com/@GianmarcoMarzotto" target="_blank" rel="noopener">YouTube</a><a href="https://t.me/gianmarcomarzotto" target="_blank" rel="noopener">Telegram</a><a href="https://marzottogianmarco.substack.com/" target="_blank" rel="noopener">Newsletter</a></div>
<div class="col"><a href="{SITE}/">gianmarcomarzotto.com</a><a href="{SITE}/coaching/">{e(t['coaching'])}</a><p>Currency Strength · W{D['week']} / {D['year']}</p></div>
</div>
<p class="foot-legal">© {D['year']} EVOFIN GROWTH PARTNERS L.L.C.-FZ · Dubai, UAE. {e(t['legal'])}</p>
</div></footer>
"""

    def script(self):
        h = self.D.get("history") or {}
        data = {"weeks": [f"W{w}" for w in h.get("weeks", [])], "scores": h.get("scores", {}),
                "colors": {k: CCY_COLOR.get(k, "#9C9482") for k in h.get("scores", {})}, "R": self.R}
        js = """
(function(){
  var els=document.querySelectorAll('.rev');
  if(!('IntersectionObserver' in window)){els.forEach(function(x){x.classList.add('in')});}
  else{var io=new IntersectionObserver(function(en){en.forEach(function(x){if(x.isIntersecting){x.target.classList.add('in');io.unobserve(x.target);}});},{threshold:0.08,rootMargin:'0px 0px -40px 0px'});els.forEach(function(x){io.observe(x)});}
  var b=document.getElementById('onlyHigh'),cal=document.getElementById('cal');
  if(b&&cal){b.addEventListener('click',function(){var on=b.getAttribute('aria-pressed')!=='true';b.setAttribute('aria-pressed',on);cal.classList.toggle('only-high',on);});}
  var cv=document.getElementById('trend');
  if(!cv||!window.Chart||!DATA.weeks.length)return;
  var mono="'JetBrains Mono',monospace";
  Chart.defaults.font.family=mono;Chart.defaults.font.size=11;Chart.defaults.color='#9C9482';
  var codes=Object.keys(DATA.scores);
  function hexA(h,a){var n=parseInt(h.slice(1),16);return 'rgba('+(n>>16)+','+((n>>8)&255)+','+(n&255)+','+a+')';}
  var chart=new Chart(cv,{type:'line',data:{labels:DATA.weeks,datasets:codes.map(function(c){return{label:c,data:DATA.scores[c],borderColor:DATA.colors[c],backgroundColor:DATA.colors[c],borderWidth:2,pointRadius:3,pointHoverRadius:6,pointBorderWidth:0,cubicInterpolationMode:'monotone'};})},
    options:{responsive:true,maintainAspectRatio:false,interaction:{mode:'index',intersect:false},
      plugins:{legend:{display:false},tooltip:{backgroundColor:'#1A1714',borderColor:'#332C23',borderWidth:1,titleColor:'#F1ECE3',bodyColor:'#D2CABC',padding:12,boxPadding:4,usePointStyle:true,
        itemSort:function(a,b){return b.parsed.y-a.parsed.y},
        callbacks:{label:function(x){var v=x.parsed.y;return ' '+x.dataset.label+'  '+(v>0?'+':v<0?'\\u2212':'')+Math.abs(v);}}}},
      scales:{x:{grid:{color:'rgba(51,44,35,.55)'},border:{color:'#332C23'}},
        y:{min:-DATA.R,max:DATA.R,ticks:{stepSize:2,callback:function(v){return v>0?'+'+v:v<0?'\\u2212'+Math.abs(v):'0';}},
          grid:{color:function(c){return c.tick.value===0?'#8C7645':'rgba(51,44,35,.55)';}},border:{display:false}}}}});
  var tg=document.getElementById('tg'),sel=new Set();
  function apply(){
    tg.querySelectorAll('button').forEach(function(x){var c=x.dataset.c;x.setAttribute('aria-pressed',c==='*'?sel.size===0:sel.has(c));});
    tg.classList.toggle('focusing',sel.size>0);
    chart.data.datasets.forEach(function(ds){var on=sel.size===0||sel.has(ds.label);ds.borderColor=on?DATA.colors[ds.label]:hexA(DATA.colors[ds.label],.12);ds.backgroundColor=ds.borderColor;ds.borderWidth=sel.has(ds.label)?3:2;ds.order=on?0:1;});
    chart.update();
  }
  tg.addEventListener('click',function(ev){var x=ev.target.closest('button');if(!x)return;var c=x.dataset.c;if(c==='*')sel.clear();else if(sel.has(c))sel.delete(c);else sel.add(c);apply();});
})();
"""
        return (f'<script src="{CHART_JS}"></script>\n<script>var DATA={json.dumps(data)};{js}</script>\n</body>\n</html>\n')

    def render(self):
        return (self.head() + self.header() + self.hero() + self.s_macro() + self.s_ranking() +
                self.s_dashboard() + self.s_outlook() + self.s_calendar() + self.s_watch() +
                self.s_final() + self.footer() + self.script())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--out", default="dist")
    ap.add_argument("--images", nargs="*", default=[], help="image files to include in the VIP report")
    ap.add_argument("--vip-url", help="public URL of the VIP Italian page (for canonical/hreflang)")
    ap.add_argument("--preview-url", help="public URL of the Italian preview page")
    a = ap.parse_args()
    D = json.load(open(a.data, encoding="utf-8"))

    imgs = list(D.get("images") or [])
    vip_dir = os.path.join(a.out, "vip")
    os.makedirs(os.path.join(vip_dir, "en"), exist_ok=True)
    if a.images:
        os.makedirs(os.path.join(vip_dir, "img"), exist_ok=True)
        given = list(imgs)  # optional alt/caption per image, in the same order as --images
        imgs = []
        for i, p in enumerate(a.images, 1):
            ext = os.path.splitext(p)[1].lower() or ".png"
            name = f"w{D['week']}-{i}{ext}"
            shutil.copyfile(p, os.path.join(vip_dir, "img", name))
            m = given[i - 1] if len(given) >= i else {}
            imgs.append({"file": name, "alt": m.get("alt", {"it": f"Grafico {i}", "en": f"Chart {i}"}),
                         "caption": m.get("caption")})

    urls = {}
    if a.vip_url:
        u = a.vip_url.rstrip("/") + "/"
        urls.update(vip_it=u, vip_en=u + "en/")
    if a.preview_url:
        u = a.preview_url.rstrip("/") + "/"
        urls.update(preview_it=u, preview_en=u + "en/")

    out = {
        os.path.join(vip_dir, "index.html"): Report(D, "it", "vip", imgs, urls),
        os.path.join(vip_dir, "en", "index.html"): Report(D, "en", "vip", imgs, urls),
        os.path.join(a.out, "preview", "index.html"): Report(D, "it", "preview", [], urls),
        os.path.join(a.out, "preview", "en", "index.html"): Report(D, "en", "preview", [], urls),
    }
    for path, rep in out.items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(rep.render())
        print("wrote", path, f"({os.path.getsize(path)//1024} KB)")


if __name__ == "__main__":
    main()
