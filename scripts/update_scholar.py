"""Fetch citation metrics and the paper list from Google Scholar into assets/data/scholar.js.

The workflow does not publish the result directly: it opens a pull request that the
owner approves (Merge = agree) or rejects (Close = disagree). This script writes:
  * assets/data/scholar.js                    the new data (on the update branch)
  * $SUMMARY_FILE (default scholar_summary.md) what changed, used as the request text
  * GitHub output 'changed' and 'fingerprint'

Source: SerpAPI when the SERPAPI_KEY secret is set (reliable), else the Scholar page.
"""
import datetime, hashlib, json, os, re, sys, time

import requests
from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import datafile  # noqa: E402

SCHOLAR_ID = os.environ.get("SCHOLAR_ID", "a98oUrsAAAAJ")
HEADERS = {"User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"), "Accept-Language": "en-US,en;q=0.9"}
METRICS = ["citations", "h_index", "i10_index", "citations_since", "h_index_since", "i10_index_since"]


def from_serpapi():
    key = os.environ.get("SERPAPI_KEY")
    if not key:
        return None
    try:
        out, arts, start = {}, [], 0
        while True:
            r = requests.get("https://serpapi.com/search.json", timeout=60, params={
                "engine": "google_scholar_author", "author_id": SCHOLAR_ID, "hl": "en",
                "sort": "pubdate", "num": 100, "start": start, "api_key": key})
            r.raise_for_status()
            js = r.json()
            if "error" in js:
                raise RuntimeError(js["error"])
            if start == 0:
                for row in js["cited_by"]["table"]:
                    for k, v in row.items():
                        vals = list(v.values())
                        out[k], out[k + "_since"] = int(vals[0]), int(vals[1])
                graph = js["cited_by"].get("graph") or []
                out["citations_per_year"] = {str(g["year"]): g["citations"] for g in graph}
            page = js.get("articles") or []
            arts += [{"title": a.get("title", "").strip(), "authors": a.get("authors", ""),
                      "venue": a.get("publication", ""), "year": str(a.get("year") or ""),
                      "cited_by": int((a.get("cited_by") or {}).get("value") or 0), "link": a.get("link", "")}
                     for a in page]
            if len(page) < 100 or start >= 900:
                break
            start += 100
        out["articles"] = [a for a in arts if a["title"]]
        print(f"SerpAPI: {len(out['articles'])} papers, {out.get('citations')} citations.")
        return out
    except Exception as ex:  # noqa: BLE001
        print(f"SerpAPI failed: {ex}")
        return None


def from_scholar():
    url = f"https://scholar.google.com/citations?user={SCHOLAR_ID}&hl=en&sortby=pubdate&cstart=0&pagesize=100"
    try:
        r = requests.get(url, headers=HEADERS, timeout=30)
        if r.status_code != 200:
            print(f"Scholar returned HTTP {r.status_code}.")
            return None
        soup = BeautifulSoup(r.text, "html.parser")
        cells = [td.get_text(strip=True).replace(",", "") for td in soup.select("#gsc_rsb_st td.gsc_rsb_std")]
        if len(cells) < 6 or not all(c.isdigit() for c in cells[:6]):
            print("Scholar page did not contain metrics (possible CAPTCHA).")
            return None
        out = dict(zip(METRICS[:1] + ["citations_since", "h_index", "h_index_since", "i10_index", "i10_index_since"],
                       [int(c) for c in cells[:6]]))
        arts = []
        for tr in soup.select("tr.gsc_a_tr"):
            t, gray = tr.select_one("a.gsc_a_at"), tr.select("div.gs_gray")
            c, y = tr.select_one("a.gsc_a_ac"), tr.select_one("span.gsc_a_h")
            if not t:
                continue
            ct = c.get_text(strip=True) if c else ""
            arts.append({"title": t.get_text(strip=True), "authors": gray[0].get_text(strip=True) if gray else "",
                         "venue": re.sub(r",\s*\d{4}$", "", gray[1].get_text(strip=True)) if len(gray) > 1 else "",
                         "year": y.get_text(strip=True) if y else "", "cited_by": int(ct) if ct.isdigit() else 0,
                         "link": "https://scholar.google.com" + t.get("href", "")})
        out["articles"] = arts
        print(f"Scholar page: {len(arts)} papers.")
        return out
    except requests.RequestException as ex:
        print(f"Scholar request failed: {ex}")
        return None


def fingerprint(d):
    core = {k: d.get(k) for k in METRICS + ["articles"]}
    return hashlib.sha1(json.dumps(core, sort_keys=True).encode()).hexdigest()[:12]


def summary(old, new):
    lines = ["### Google Scholar has new information for your website", "",
             "| | Website now | Google Scholar |", "|---|---|---|"]
    for k, label in [("citations", "Citations"), ("h_index", "h-index"), ("i10_index", "i10-index")]:
        a, b = old.get(k), new.get(k)
        mark = " **(changed)**" if a != b else ""
        lines.append(f"| {label} | {a if a is not None else '—'} | {b}{mark} |")
    oldt = {datafile.norm(a["title"]) for a in old.get("articles", [])}
    newt = {datafile.norm(a["title"]) for a in new.get("articles", [])}
    added = [a for a in new.get("articles", []) if datafile.norm(a["title"]) not in oldt]
    removed = [a for a in old.get("articles", []) if datafile.norm(a["title"]) not in newt]
    oldc = {datafile.norm(a["title"]): a.get("cited_by", 0) for a in old.get("articles", [])}
    moved = [a for a in new.get("articles", []) if datafile.norm(a["title"]) in oldc and oldc[datafile.norm(a["title"])] != a.get("cited_by", 0)]
    if not old.get("articles"):
        lines += ["", f"**First import:** {len(added)} papers from Google Scholar will be matched with your publication list. "
                  "Papers already on the website keep their impact factor and badges; papers only on Scholar are added."]
    else:
        if added:
            lines += ["", f"**New papers on Scholar ({len(added)}):**"] + [f"- {a['title']} — *{a['venue'] or 'no venue'}*, {a['year']}" for a in added]
        if removed:
            lines += ["", f"**No longer on Scholar ({len(removed)}):**"] + [f"- {a['title']}" for a in removed]
        if moved:
            lines += ["", f"**Papers with new citations:** {len(moved)}"]
    lines += ["", "---", "**Agree?** Click **Merge pull request** → **Confirm merge**. The website updates in about 2 minutes.",
              "**Disagree?** Click **Close pull request**. Nothing changes, and you will not be asked about this same update again.",
              "", "*To hide a single wrong paper permanently, use “Remove / hide item” on the website's Manage page.*",
              "", f"<!-- fingerprint: {fingerprint(new)} -->"]
    return "\n".join(lines)


def output(**kw):
    gh = os.environ.get("GITHUB_OUTPUT")
    if gh:
        with open(gh, "a") as f:
            for k, v in kw.items():
                f.write(f"{k}={v}\n")
    print(kw)


def main():
    new = from_serpapi() or from_scholar()
    if not new:
        print("Could not get data from Google Scholar; nothing to do.")
        output(changed="false", fingerprint="")
        return 0
    old = datafile.load("scholar", {}) or {}
    if fingerprint(old) == fingerprint(new):
        print("Website already matches Google Scholar.")
        output(changed="false", fingerprint=fingerprint(new))
        return 0
    with open(os.environ.get("SUMMARY_FILE", "scholar_summary.md"), "w", encoding="utf-8") as f:
        f.write(summary(old, new))
    new["updated"] = datetime.date.today().isoformat()
    new["scholar_id"] = SCHOLAR_ID
    datafile.save("scholar", new)
    output(changed="true", fingerprint=fingerprint(new),
           title=f"Google Scholar update: {new.get('citations')} citations, h-index {new.get('h_index')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
