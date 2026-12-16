"""Update the website from Google Scholar: citation metrics and the publication list.

What it updates
  * assets/data/scholar.json              metrics + full paper list from Scholar
  * elements marked data-scholar="..."     citations, h_index, i10_index, n_journal, ... , updated
  * <!-- SCHOLAR-PUBS:START/END -->        the list on publications.html
  * <!-- SCHOLAR-RECENT:START/END -->      "Recent Publications" on index.html

Badges (IF, Q1), publisher links and journal/conference/book types for known papers
come from assets/data/pub_extras.json; papers new on Scholar are classified from
their venue name and linked to Scholar.

Sources: SerpAPI first when the SERPAPI_KEY secret is set (reliable), otherwise the
Scholar page directly. If nothing can be fetched, the site is left unchanged.
"""
import datetime, glob, html, json, os, re, sys, time

import requests
from bs4 import BeautifulSoup

SCHOLAR_ID = os.environ.get("SCHOLAR_ID", "a98oUrsAAAAJ")
ME = {"H Yar", "Hikmat Yar"}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "assets", "data")
JSON_PATH = os.path.join(DATA, "scholar.json")
HEADERS = {"User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"),
           "Accept-Language": "en-US,en;q=0.9"}
e = html.escape


# ----------------------------------------------------------------- fetching
def from_serpapi():
    key = os.environ.get("SERPAPI_KEY")
    if not key:
        return None
    try:
        out, articles, start = {}, [], 0
        while True:
            r = requests.get("https://serpapi.com/search.json", timeout=60, params={
                "engine": "google_scholar_author", "author_id": SCHOLAR_ID, "hl": "en",
                "sort": "pubdate", "num": 100, "start": start, "api_key": key})
            r.raise_for_status()
            js = r.json()
            if "error" in js:
                raise RuntimeError(js["error"])
            if start == 0:
                cb = js["cited_by"]
                for row in cb["table"]:
                    for k, v in row.items():
                        vals = list(v.values())
                        out[k] = int(vals[0])
                        out[k + "_since"] = int(vals[1])
                graph = cb.get("graph") or []
                if graph:
                    out["citations_per_year"] = {str(g["year"]): g["citations"] for g in graph}
            page = js.get("articles") or []
            for a in page:
                articles.append({
                    "title": a.get("title", "").strip(),
                    "authors": a.get("authors", ""),
                    "venue": a.get("publication", ""),
                    "year": str(a.get("year") or ""),
                    "cited_by": int((a.get("cited_by") or {}).get("value") or 0),
                    "link": a.get("link", ""),
                })
            if len(page) < 100 or start >= 900:
                break
            start += 100
        out["articles"] = articles
        print(f"SerpAPI: {len(articles)} papers.")
        return out
    except Exception as ex:  # noqa: BLE001
        print(f"SerpAPI failed: {ex}")
        return None


def parse_scholar_html(page):
    soup = BeautifulSoup(page, "html.parser")
    cells = [td.get_text(strip=True).replace(",", "") for td in soup.select("#gsc_rsb_st td.gsc_rsb_std")]
    if len(cells) < 6 or not all(c.isdigit() for c in cells[:6]):
        return None
    c = [int(x) for x in cells[:6]]
    out = {"citations": c[0], "citations_since": c[1], "h_index": c[2],
           "h_index_since": c[3], "i10_index": c[4], "i10_index_since": c[5]}
    years = [y.get_text(strip=True) for y in soup.select(".gsc_g_t")]
    counts = [a.get_text(strip=True) for a in soup.select(".gsc_g_a")]
    if years and len(years) == len(counts):
        out["citations_per_year"] = {y: int(n or 0) for y, n in zip(years, counts)}
    arts = []
    for tr in soup.select("tr.gsc_a_tr"):
        t = tr.select_one("a.gsc_a_at")
        gray = tr.select("div.gs_gray")
        cited = tr.select_one("a.gsc_a_ac")
        year = tr.select_one("span.gsc_a_h")
        if not t:
            continue
        arts.append({
            "title": t.get_text(strip=True),
            "authors": gray[0].get_text(strip=True) if gray else "",
            "venue": re.sub(r",\s*\d{4}$", "", gray[1].get_text(strip=True)) if len(gray) > 1 else "",
            "year": year.get_text(strip=True) if year else "",
            "cited_by": int(cited.get_text(strip=True) or 0) if cited and cited.get_text(strip=True).isdigit() else 0,
            "link": "https://scholar.google.com" + t.get("href", "") if t.get("href", "").startswith("/") else t.get("href", ""),
        })
    if arts:
        out["articles"] = arts
    return out


def from_scholar():
    url = f"https://scholar.google.com/citations?user={SCHOLAR_ID}&hl=en&sortby=pubdate&cstart=0&pagesize=100"
    for attempt in range(2):
        try:
            r = requests.get(url, headers=HEADERS, timeout=30)
            if r.status_code == 200:
                data = parse_scholar_html(r.text)
                if data:
                    print(f"Scholar page: {len(data.get('articles', []))} papers.")
                    return data
                print("Scholar page fetched but metrics not found (possible CAPTCHA).")
            else:
                print(f"Scholar returned HTTP {r.status_code}.")
        except requests.RequestException as ex:
            print(f"Scholar request failed: {ex}")
        time.sleep(8)
    return None


# ----------------------------------------------------------------- rendering
def norm(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())


CONF_WORDS = ("conference", "proceedings", "symposium", "workshop", "congress", "phm korea",
              "next generation computing", "icngc", "smarttech", "dese", "etme", "academic conference")
BOOK_WORDS = ("book", "chapter", "crc press", "springer nature switzerland", "korean society of next generation computing")


def classify(venue):
    v = venue.lower()
    if any(w in v for w in BOOK_WORDS):
        return "book"
    if any(w in v for w in CONF_WORDS):
        return "conference"
    return "journal"


def fmt_authors(authors, lab):
    out = []
    for n in [x.strip() for x in authors.split(",") if x.strip()]:
        if n in ME:
            out.append(f'<span class="me">{e(n)}</span>')
        elif n in lab:
            out.append(f'<span class="lab">{e(n)}</span>')
        else:
            out.append(e(n))
    return ", ".join(out)


def enrich(articles, extras):
    papers = extras.get("papers", {})
    res = []
    for a in articles:
        if not a["title"]:
            continue
        x = papers.get(norm(a["title"]), {})
        res.append(dict(a, kind=x.get("kind") or classify(a["venue"]), link=x.get("link") or a["link"],
                        flags=x.get("flags", []), award=x.get("award", "")))
    return res


def li(p, lab):
    title = (f'<a class="title" href="{e(p["link"])}" target="_blank" rel="noopener">{e(p["title"])}</a>'
             if p["link"] else f'<span class="title">{e(p["title"])}</span>')
    badges = "".join(f'<span class="badge{" q1" if f == "Q1" else ""}">{e(f)}</span>' for f in p["flags"])
    first = p["authors"].split(",")[0].strip() if p["authors"] else ""
    if first in ME:
        badges += '<span class="badge first">First author</span>'
    if p["award"]:
        badges += f'<span class="badge first">{e(p["award"])}</span>'
    if p["cited_by"]:
        badges += f'<span class="badge">Cited by {p["cited_by"]}</span>'
    venue = f'<span class="venue">{e(p["venue"])}</span>' if p["venue"] else ""
    year = p["year"] or "n.d."
    s = f'{p["authors"]} {p["title"]} {p["venue"]} {p["year"]}'.lower()
    return (f'<li data-kind="{p["kind"]}" data-year="{e(p["year"])}" data-s="{e(s)}">{fmt_authors(p["authors"], lab)}, '
            f'“{title},” {venue}{", " if venue else ""}{e(year)}.' + (f'<div class="badges">{badges}</div>' if badges else "") + "</li>")


def render_pubs(papers, lab):
    titles = {"journal": "Journal Articles", "conference": "Conference Papers", "book": "Book Chapters &amp; Local Journals"}
    out = []
    for kind, heading in titles.items():
        items = [p for p in papers if p["kind"] == kind]
        if not items:
            continue
        block = f'<div class="kind" data-kind="{kind}"><h2 class="block">{heading}</h2>'
        years = sorted({p["year"] for p in items}, key=lambda y: (y.isdigit(), y), reverse=True)
        for y in years:
            block += (f'<div class="year-block" data-kind="{kind}"><h3 class="pub-year">{e(y or "Undated")}</h3><ol class="pubs">'
                      + "".join(li(p, lab) for p in items if p["year"] == y) + "</ol></div>")
        out.append(block + "</div>")
    return "\n".join(out)


def replace_block(text, name, inner):
    pat = re.compile(rf"(<!-- {name}:START -->)(.*?)(<!-- {name}:END -->)", re.S)
    return pat.sub(lambda m: m.group(1) + "\n" + inner + "\n" + m.group(3), text)


def patch_values(text, data):
    pat = re.compile(r'(<(\w+)\b[^>]*\bdata-scholar="([a-z0-9_]+)"[^>]*>)(.*?)(</\2>)', re.S)

    def repl(m):
        v = data.get(m.group(3))
        if v is None:
            return m.group(0)
        return m.group(1) + (f"{v:,}" if isinstance(v, int) else e(str(v))) + m.group(5)
    return pat.sub(repl, text)


# ----------------------------------------------------------------- main
def main():
    data = from_serpapi() or from_scholar()
    if not data:
        print("Could not get data from SerpAPI or Google Scholar; leaving the site unchanged.")
        return 0

    old = json.load(open(JSON_PATH, encoding="utf-8")) if os.path.exists(JSON_PATH) else {}
    if not data.get("articles") and old.get("articles"):
        data["articles"] = old["articles"]          # keep last good list if this fetch had none

    keys = ["citations", "h_index", "i10_index", "citations_since", "h_index_since",
            "i10_index_since", "citations_per_year", "articles"]
    if old and all(old.get(k) == data.get(k) for k in keys):
        print("Nothing changed on Google Scholar.")
        return 0

    extras_path = os.path.join(DATA, "pub_extras.json")
    extras = json.load(open(extras_path, encoding="utf-8")) if os.path.exists(extras_path) else {}
    lab = set(extras.get("lab_members", []))

    papers = enrich(data.get("articles", []), extras)
    if papers:
        data["n_journal"] = sum(p["kind"] == "journal" for p in papers)
        data["n_conference"] = sum(p["kind"] == "conference" for p in papers)
        data["n_book"] = sum(p["kind"] == "book" for p in papers)
    data["updated"] = datetime.date.today().isoformat()
    data["scholar_id"] = SCHOLAR_ID
    os.makedirs(DATA, exist_ok=True)
    json.dump(data, open(JSON_PATH, "w", encoding="utf-8"), indent=1, ensure_ascii=False)

    changed = []
    for path in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True):
        text = open(path, encoding="utf-8").read()
        new = patch_values(text, data)
        if papers:
            new = replace_block(new, "SCHOLAR-PUBS", render_pubs(papers, lab))
            new = replace_block(new, "SCHOLAR-RECENT", '<ol class="pubs">' + "".join(li(p, lab) for p in papers[:5]) + "</ol>")
        if new != text:
            open(path, "w", encoding="utf-8").write(new)
            changed.append(os.path.relpath(path, ROOT))
    print("Metrics:", {k: data.get(k) for k in ["citations", "h_index", "i10_index"]},
          "| papers:", len(papers), {k: data.get(k) for k in ["n_journal", "n_conference", "n_book"]})
    print("Files changed:", ", ".join(changed) or "(json only)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
