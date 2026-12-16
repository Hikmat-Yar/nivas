"""Fetch citation metrics from Google Scholar and write them into the website.

Updates:
  * assets/data/scholar.json
  * every element with a data-scholar="..." attribute in the site's .html files
    (citations, h_index, i10_index, citations_since, h_index_since, i10_index_since, updated)

Source order: Google Scholar profile page directly, then SerpAPI if the
SERPAPI_KEY environment variable is set. If both fail, nothing is changed
and the script exits without error, so the site keeps its last numbers.
"""
import datetime, glob, json, os, re, sys, time

import requests
from bs4 import BeautifulSoup

SCHOLAR_ID = os.environ.get("SCHOLAR_ID", "a98oUrsAAAAJ")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON_PATH = os.path.join(ROOT, "assets", "data", "scholar.json")
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"),
    "Accept-Language": "en-US,en;q=0.9",
}


def parse_scholar_html(page):
    """Return metrics from a Google Scholar profile page, or None."""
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
    return out


def from_scholar():
    url = f"https://scholar.google.com/citations?user={SCHOLAR_ID}&hl=en"
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=30)
            if r.status_code == 200:
                data = parse_scholar_html(r.text)
                if data:
                    return data
                print("Scholar page fetched but metrics not found (possible CAPTCHA).")
            else:
                print(f"Scholar returned HTTP {r.status_code}.")
        except requests.RequestException as ex:
            print(f"Scholar request failed: {ex}")
        time.sleep(10 * (attempt + 1))
    return None


def from_serpapi():
    key = os.environ.get("SERPAPI_KEY")
    if not key:
        return None
    try:
        r = requests.get("https://serpapi.com/search.json", timeout=60, params={
            "engine": "google_scholar_author", "author_id": SCHOLAR_ID, "hl": "en", "api_key": key})
        r.raise_for_status()
        table = r.json()["cited_by"]["table"]
        pick = lambda k: table_value(table, k)
        out = {"citations": pick("citations")[0], "citations_since": pick("citations")[1],
               "h_index": pick("h_index")[0], "h_index_since": pick("h_index")[1],
               "i10_index": pick("i10_index")[0], "i10_index_since": pick("i10_index")[1]}
        graph = r.json()["cited_by"].get("graph") or []
        if graph:
            out["citations_per_year"] = {str(g["year"]): g["citations"] for g in graph}
        return out
    except Exception as ex:  # noqa: BLE001
        print(f"SerpAPI failed: {ex}")
        return None


def table_value(table, key):
    for row in table:
        if key in row:
            vals = list(row[key].values())
            return int(vals[0]), int(vals[1])
    raise KeyError(key)


def fmt(key, value):
    return f"{value:,}" if isinstance(value, int) else str(value)


def patch_html(data):
    pattern = re.compile(r'(<(\w+)\b[^>]*\bdata-scholar="([a-z0-9_]+)"[^>]*>)(.*?)(</\2>)', re.S)
    changed = []
    for path in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True):
        text = open(path, encoding="utf-8").read()

        def repl(m):
            key = m.group(3)
            return m.group(1) + fmt(key, data[key]) + m.group(5) if key in data else m.group(0)

        new = pattern.sub(repl, text)
        if new != text:
            open(path, "w", encoding="utf-8").write(new)
            changed.append(os.path.relpath(path, ROOT))
    return changed


def main():
    data = from_scholar() or from_serpapi()
    if not data:
        print("Could not get metrics from Google Scholar or SerpAPI; leaving the site unchanged.")
        return 0

    old = {}
    if os.path.exists(JSON_PATH):
        old = json.load(open(JSON_PATH, encoding="utf-8"))
    metrics_keys = ["citations", "h_index", "i10_index", "citations_since", "h_index_since", "i10_index_since"]
    if old and all(old.get(k) == data.get(k) for k in metrics_keys) and old.get("citations_per_year") == data.get("citations_per_year"):
        print("Metrics unchanged:", {k: data[k] for k in metrics_keys})
        return 0

    data["updated"] = datetime.date.today().isoformat()
    data["scholar_id"] = SCHOLAR_ID
    os.makedirs(os.path.dirname(JSON_PATH), exist_ok=True)
    json.dump(data, open(JSON_PATH, "w", encoding="utf-8"), indent=2)
    files = patch_html(data)
    print("Updated metrics:", {k: data[k] for k in metrics_keys})
    print("Files changed:", ", ".join(files) or "(json only)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
