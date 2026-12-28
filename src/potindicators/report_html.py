"""The static dashboard in the Plain design of priceofthinking.com (Dec 2026).

An orange header, then the list: the four indicators with their latest values. The
charts, tables and method follow on a white page. No scripts, no dark mode. The styles
are static/plain.css, cut from the book site's theme; the fonts load from that site.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
from pathlib import Path

import pandas as pd

from .config import DOCS

STATIC = Path(__file__).resolve().parent / "static"
REPO = "https://github.com/allangiraf-hub/price-of-thinking-indicators"
SITE = "https://indicators.priceofthinking.com/"
BOOK = "https://priceofthinking.com/"
CHAPTER = "https://priceofthinking.com/chapters/the-boom/"
RETURNS = "https://returns.priceofthinking.com/"
TITLE = "AI boom indicators"
LINE = ("Four indicators of whether the AI investment boom is being financed in a way "
        "that can absorb disappointment.")

COMPANY = {"MSFT": "Microsoft", "GOOGL": "Alphabet", "AMZN": "Amazon",
           "META": "Meta", "ORCL": "Oracle"}


def _day(iso: str) -> str:
    d = dt.date.fromisoformat(str(iso)[:10])
    return f"{d.day} {d:%B %Y}"


def _head() -> str:
    css = (STATIC / "plain.css").read_text()
    font = BOOK + "fonts/FormaDJR-VF.woff2"
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>{TITLE} — The Price of Thinking</title>
<meta name="description" content="{html.escape(LINE)}">
<meta name="author" content="Allan Pedersen">
<link rel="canonical" href="{SITE}">
<meta property="og:title" content="{TITLE}">
<meta property="og:description" content="{html.escape(LINE)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE}">
<meta property="og:image" content="{BOOK}images/og.png">
<meta property="og:site_name" content="The Price of Thinking">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" sizes="32x32" href="{BOOK}img/favicon-32.png">
<link rel="icon" type="image/svg+xml" href="{BOOK}img/favicon.svg">
<link rel="preload" href="{font}" as="font" type="font/woff2" crossorigin>
<style>
{css}</style>
</head>"""


def _svg(file: str, alt: str) -> str:
    """The chart's SVG, ready to inline: named, sized by the page, ids unique to the file."""
    path = (DOCS / file).with_suffix(".svg")
    s = path.read_text()
    s = s[s.index("<svg"):]
    s = re.sub(r"<metadata>.*?</metadata>", "", s, flags=re.S)
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    tag, rest = s[:s.index(">")], s[s.index(">"):]
    tag = re.sub(r'\s(?:width|height)="[^"]*"', "", tag)
    key = path.stem
    rest = re.sub(r'\bid="', f'id="{key}-', rest)
    rest = re.sub(r'(xlink:href="#|url\(#)', rf"\g<1>{key}-", rest)
    rest = re.sub(r"'Forma DJR Text'[^;\"]*", "var(--sans)", rest)
    return f'{tag} role="img" aria-label="{html.escape(alt)}"{rest}'.strip()


def _figure(f) -> str:
    return f"""<figure class="fig fig--scroll">
<div class="fig__title">{html.escape(f.title)}<span class="label">{html.escape(f.measure)}</span></div>
<div class="fig__plate" data-small-type style="--fig-minw:30rem" tabindex="0" role="region" aria-label="Chart, scrolls sideways on a small screen">{_svg(f.file, f.alt)}</div>
<figcaption>Source: {html.escape(f.source)}</figcaption>
</figure>"""


def depreciation_rows(depr: pd.DataFrame) -> list[dict]:
    rows = []
    for ticker, grp in depr.groupby("ticker"):
        chg = grp.dropna(subset=["life_changed_to_yrs"])
        explicit = chg.dropna(subset=["life_changed_from_yrs"])
        chg = explicit if not explicit.empty else chg
        rng = grp.dropna(subset=["equip_life_max_yrs"])
        if not chg.empty:
            r = chg.iloc[-1]
            rows.append({"ticker": ticker, "life": float(r["life_changed_to_yrs"]),
                         "from": float(r["life_changed_from_yrs"]) if pd.notna(r["life_changed_from_yrs"]) else None})
        elif not rng.empty:
            rows.append({"ticker": ticker, "life": float(rng.iloc[-1]["equip_life_max_yrs"]), "from": None})
    return rows


def _data(capex_rev, fin_mix, depr, gpu, generated: str) -> dict:
    return {
        "generated": generated,
        "capex": [
            {"year": int(r.year), "capex": round(float(r.capex_usd_bn), 1),
             "revenue": None if pd.isna(r.ai_revenue_usd_bn) else float(r.ai_revenue_usd_bn),
             "ratio": None if pd.isna(r.capex_to_revenue) else float(r.capex_to_revenue)}
            for r in capex_rev.itertuples()
        ],
        "financing": [
            {"ticker": r.ticker, "year": int(r.year), "ratio": round(float(r.capex_to_ocf), 3)}
            for r in fin_mix.itertuples() if pd.notna(r.capex_to_ocf)
        ],
        "depreciation": depreciation_rows(depr),
        "gpu": [
            {"date": r.date if isinstance(r.date, str) else str(r.date)[:10], "model": r.gpu_model,
             "usd": float(r.median_usd_hr)}
            for r in gpu.itertuples()
        ],
    }


def _values(data: dict) -> dict:
    """The latest value of each indicator, for its row in the list."""
    withratio = [d for d in data["capex"] if d["ratio"]]
    cap = withratio[-1] if withratio else None
    maxy = max((d["year"] for d in data["financing"]), default=None)
    worst = max((d for d in data["financing"] if d["year"] == maxy), key=lambda d: d["ratio"], default=None)
    cut = next((d for d in data["depreciation"] if d["from"] and d["from"] > d["life"]), None)
    models = sorted({d["model"] for d in data["gpu"]})
    pick = "B200" if "B200" in models else (models[0] if models else None)
    gpu = max((d for d in data["gpu"] if d["model"] == pick), key=lambda d: d["date"], default=None)
    none = ("—", "")
    return {
        "capex": (f'{cap["ratio"]:.1f} to 1', str(cap["year"])) if cap else none,
        "depr": (f'{cut["from"]:.0f} to {cut["life"]:.0f} years', COMPANY.get(cut["ticker"], cut["ticker"]))
                if cut else ("None shortened", ""),
        "fin": (f'{worst["ratio"]:.1f} times', f'{COMPANY.get(worst["ticker"], worst["ticker"])}, {worst["year"]}')
               if worst else none,
        "gpu": (f'${gpu["usd"]:.2f} an hour', f'{pick}, last seen {_day(gpu["date"])}') if gpu else none,
    }


def _table(caption: str, head: list[tuple[str, bool]], rows: list[list[str]]) -> str:
    def cell(tag, text, num, scope=""):
        return f'<{tag}{scope}{" class=n" if num else ""}>{html.escape(text)}</{tag}>'

    th = "".join(cell("th", h, num, ' scope="col"') for h, num in head)
    body = "".join("<tr>" + "".join(cell("td", c, head[i][1]) for i, c in enumerate(r)) + "</tr>" for r in rows)
    return (f'<details><summary>The numbers</summary><div class="table-wrap" tabindex="0" '
            f'role="region" aria-label="{html.escape(caption)}"><table><thead><tr>{th}</tr></thead>'
            f"<tbody>{body}</tbody></table></div></details>")


def _tables(data: dict) -> dict:
    t = {}
    rows = [[str(d["year"]), f'{d["capex"]:.1f}',
             f'{d["revenue"]:.0f}' if d["revenue"] else "—",
             f'{d["ratio"]:.1f} to 1' if d["ratio"] else "—"] for d in data["capex"] if d["year"] >= 2019]
    t["capex"] = _table("Capex and estimated AI revenue by year",
                        [("Year", False), ("Capex, $bn", True), ("AI revenue, $bn", True), ("Capex : revenue", True)], rows)
    rows = [[COMPANY.get(d["ticker"], d["ticker"]), f'{d["life"]:.1f}',
             f'{d["from"]:.0f}' if d["from"] else "—"] for d in data["depreciation"]]
    t["depr"] = _table("Disclosed server life by company",
                       [("Company", False), ("Life, years", True), ("Changed from, years", True)], rows)
    years = sorted({d["year"] for d in data["financing"] if d["year"] >= 2019})
    tick = sorted({d["ticker"] for d in data["financing"]})
    look = {(d["ticker"], d["year"]): d["ratio"] for d in data["financing"]}
    rows = [[COMPANY.get(k, k)] + [f'{look[(k, y)]:.2f}' if (k, y) in look else "—" for y in years] for k in tick]
    t["fin"] = _table("Capex divided by operating cash flow, by company and year",
                      [("Company", False)] + [(str(y), True) for y in years], rows)
    rows = []
    for m in sorted({d["model"] for d in data["gpu"]}):
        g = sorted((d for d in data["gpu"] if d["model"] == m), key=lambda d: d["date"])
        rows.append([m, g[0]["date"], f'{g[0]["usd"]:.2f}', g[-1]["date"], f'{g[-1]["usd"]:.2f}', str(len(g))])
    t["gpu"] = _table("Median rental price by GPU model",
                      [("Model", False), ("First week", False), ("First, USD/hr", True), ("Latest week", False), ("Latest, USD/hr", True), ("Weeks", True)], rows)
    return t


METHOD = [
    "<strong>No API keys.</strong> EDGAR requires only a User-Agent header; FRED is read through the public <code>fredgraph.csv</code> endpoint; the vast.ai marketplace is public.",
    "<strong>Cash-flow XBRL values are year-to-date;</strong> quarterly figures are derived by differencing within the fiscal year.",
    "<strong>Companies differ in tagging</strong> (Amazon books capex under <code>PaymentsToAcquireProductiveAssets</code>); tags are tried in fallback order.",
    "<strong>Extraction keeps its evidence:</strong> the depreciation table stores the verbatim sentence and filing URL for every value, so nothing rests on the parser alone.",
    "<strong>Curated inputs are few and cited.</strong> AI revenue has no single official series, and private credit deals are not all in public filings; each curated row carries its source.",
]


INDICATORS = [
    ("capex", "Capital spending against AI revenue",
     "Doubt the boom if the ratio keeps widening while revenue growth stalls."),
    ("depr", "How long the servers are assumed to last",
     "Chips age like fish: watch for assumed server lives shortening toward the sceptics&rsquo; 2 to 3 years. "
     "Each value is extracted from the latest 10-K with its source sentence preserved."),
    ("fin", "Cash flow or debt",
     "A boom funded from cash flow can absorb disappointment; one funded by debt cannot. "
     "Above the dotted line, capital spending exceeds operating cash flow."),
    ("gpu", "The rental price of a chip",
     "Falling rental prices for top-end chips would be the first hard evidence of overcapacity."),
]


def build_page(data: dict, figs: dict, stamp: str) -> str:
    tables, values = _tables(data), _values(data)
    rows = "\n".join(
        f'<li><a class="row" href="#{key}"><span class="row__n">{i}</span><span class="row__t">{name}</span>'
        f'<span class="row__k">{html.escape(values[key][1])}</span>'
        f'<span class="row__v">{html.escape(values[key][0])}</span></a></li>'
        for i, (key, name, _) in enumerate(INDICATORS, 1))
    sections = "\n".join(f"""<section id="{key}" aria-labelledby="h-{key}">
<h2 id="h-{key}">{i}. {name}</h2>
<p>{why}</p>
{_figure(figs[key])}
{tables.get(key, "")}
</section>""" for i, (key, name, why) in enumerate(INDICATORS, 1))
    macro = ""
    if figs.get("macro"):
        macro = ('<section id="context" aria-labelledby="h-context"><h2 id="h-context">Two macro series</h2>\n'
                 "<p>Information-processing investment and communication construction frame the macro picture; "
                 "they are context, not indicators.</p>\n" + "\n".join(_figure(f) for f in figs["macro"]) + "</section>")
    method = "".join(f"<li>{m}</li>" for m in METHOD)
    return f"""{_head()}
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top is-book">
<h1 class="top__name">{TITLE}</h1>
<p class="top__line">{LINE}</p>
<nav class="top__links" aria-label="Site"><a href="{RETURNS}">Returns</a><a href="{BOOK}">The book</a></nav>
</header>
<main id="main">
<section class="field is-essay" style="flex:none;padding-bottom:.875rem" aria-label="The four indicators"><ul class="rows rows--values" role="list">
{rows}
</ul></section>
<div class="text">
<p>Every number comes from a public primary source: company filings with the SEC, FRED, and the GPU rental marketplace vast.ai. The one exception is AI revenue, which has no official series and is a cited estimate. These indicators accompany <a href="{CHAPTER}">chapter 9 of <em>The Price of Thinking</em></a>.</p>
<p class="small">Last refreshed {_day(stamp)}. Refreshed automatically every week. <a href="{REPO}">Code and data</a>.</p>
{sections}
{macro}
<section id="method" aria-labelledby="h-method"><h2 id="h-method">Method</h2>
<ul>{method}</ul>
<p class="small">Curated inputs carry citations in <a href="{REPO}/tree/main/data/curated">data/curated</a>. © Allan Pedersen, MIT licence.</p>
</section>
</div>
</main>
</body>
</html>
"""


def build_html(capex_rev: pd.DataFrame, fin_mix: pd.DataFrame,
               depr: pd.DataFrame, gpu: pd.DataFrame, figs: dict | None = None,
               stamp: str | None = None) -> None:
    """Write docs/index.html and docs/data.json. docs/fallback.html, an older address, gets the same page."""
    if figs is None:
        raise ValueError("build_html needs the chart figures (see report.build)")
    stamp = stamp or dt.date.today().isoformat()
    data = _data(capex_rev, fin_mix, depr, gpu, stamp)
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "data.json").write_text(json.dumps(data, indent=1))
    page = build_page(data, figs, stamp)
    (DOCS / "index.html").write_text(page)
    (DOCS / "fallback.html").write_text(page)
