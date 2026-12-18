"""Apply a website form (a GitHub issue created from .github/ISSUE_TEMPLATE) to the data files.

Environment: ISSUE_TITLE, ISSUE_BODY. Writes a short result message to $RESULT_FILE and
sets the GitHub output 'ok' (true/false).
"""
import datetime, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import datafile  # noqa: E402
from datafile import norm  # noqa: E402

NONE = {"", "_no response_", "none", "not applicable", "n/a", "-"}


def parse(body):
    """Issue-form body -> {label: value}. Checkbox fields -> list of ticked options."""
    fields, label, buf = {}, None, []
    for line in (body or "").replace("\r\n", "\n").split("\n"):
        m = re.match(r"^###\s+(.*\S)\s*$", line)
        if m:
            if label is not None:
                fields[label] = "\n".join(buf).strip()
            label, buf = m.group(1).strip(), []
        elif label is not None:
            buf.append(line)
    if label is not None:
        fields[label] = "\n".join(buf).strip()
    return fields


def val(f, *labels):
    for lab in labels:
        for k, v in f.items():
            if k.lower().startswith(lab.lower()):
                v = (v or "").strip()
                return "" if v.lower() in NONE else v
    return ""


def ticked(f, label):
    for k, v in f.items():
        if k.lower().startswith(label.lower()):
            return bool(re.search(r"-\s*\[[xX]\]", v or ""))
    return False


def add_news(date, ntype, text, link=""):
    news = datafile.load("news", []) or []
    news.insert(0, {"date": date, "type": ntype, "text": text, "link": link})
    datafile.save("news", news)


def yyyymm(d):
    d = d.strip().replace(".", "-").replace("/", "-")
    m = re.match(r"^(\d{4})(?:-(\d{1,2}))?(?:-(\d{1,2}))?$", d)
    if not m:
        raise ValueError(f"Date “{d}” is not in the form YYYY-MM (for example 2026-12).")
    return m.group(1) + (f"-{int(m.group(2)):02d}" if m.group(2) else "")


# --------------------------------------------------------------------- handlers
def do_paper(f):
    t = val(f, "Paper type").lower()
    kind = "conference" if "conference" in t else "book" if "book" in t else "journal"
    title = val(f, "Paper title")
    if not title:
        raise ValueError("The paper title is empty.")
    status = val(f, "Status") or "Published"
    year = val(f, "Year")
    if status != "Under review" and not re.fullmatch(r"\d{4}", year or ""):
        raise ValueError("Please give the year as four digits, for example 2026.")
    p = {"kind": kind, "status": status, "year": year, "authors": val(f, "Authors"), "title": title,
         "venue": val(f, "Journal", "Venue"), "details": val(f, "Volume"), "location": val(f, "Conference location"),
         "link": val(f, "DOI or link"), "impact_factor": val(f, "Impact factor").replace("IF", "").strip(),
         "quartile": val(f, "Quartile"), "indexing": val(f, "Indexing"), "award": val(f, "Award for this paper"),
         "source": "manual"}
    if p["link"] and not p["link"].startswith("http") and p["link"].startswith("10."):
        p["link"] = "https://doi.org/" + p["link"]
    papers = datafile.load("papers", []) or []
    idx = next((i for i, x in enumerate(papers) if norm(x["title"]) == norm(title)), None)
    if idx is None:
        papers.insert(0, p)
        msg = f"Added the {kind} paper “{title}”."
    else:
        papers[idx] = {**papers[idx], **{k: v for k, v in p.items() if v}}
        msg = f"Updated the existing paper “{title}”."
    datafile.save("papers", papers)
    s = datafile.load("settings", {"hidden_titles": []}) or {"hidden_titles": []}
    s["hidden_titles"] = [t for t in s.get("hidden_titles", []) if norm(t) != norm(title)]
    datafile.save("settings", s)
    if ticked(f, "News"):
        word = {"Published": "published in", "Accepted": "accepted in", "Under review": "submitted to"}.get(status, "in")
        add_news(datetime.date.today().strftime("%Y-%m"), "paper", f"“{title}” {word} {p['venue']}.", p["link"])
        msg += " Also posted on the News page."
    return msg


def do_award(f):
    title = val(f, "Title")
    if not title:
        raise ValueError("The title is empty.")
    a = {"date": yyyymm(val(f, "Date")), "category": val(f, "Type") or "Award", "title": title,
         "org": val(f, "Organization"), "description": val(f, "Description"),
         "recipient": val(f, "Recipient") or "Prof. Hikmat Yar", "link": val(f, "Link")}
    awards = datafile.load("awards", []) or []
    idx = next((i for i, x in enumerate(awards) if norm(x["title"]) == norm(title) and x["date"] == a["date"]), None)
    if idx is None:
        awards.insert(0, a)
        msg = f"Added “{title}” ({a['category']})."
    else:
        awards[idx] = a
        msg = f"Updated “{title}”."
    datafile.save("awards", awards)
    if image_urls(f.get("Photos", "")):
        n = add_album(title, "Award ceremony", a["date"], a["org"], a["description"], f.get("Photos", ""))
        msg += f" Added {n} photo(s) to the Gallery."
    if ticked(f, "News"):
        who = "" if a["recipient"] == "Prof. Hikmat Yar" else f"{a['recipient']}: "
        ntype = {"Award": "award", "Honor": "award", "Invited talk": "talk", "Research project / grant": "project"}.get(a["category"], "news")
        add_news(a["date"], ntype, f"{who}{title}" + (f", {a['org']}" if a["org"] else "") + ".", a["link"])
        msg += " Also posted on the News page."
    return msg


def do_collaborator(f):
    name, inst, country = val(f, "Full name"), val(f, "Institution"), val(f, "Country")
    if not (name and inst and country):
        raise ValueError("Name, institution and country are required.")
    c = {"name": name, "position": val(f, "Position"), "institution": inst, "department": val(f, "Department"),
         "city": val(f, "City"), "country": country, "lat": "", "lng": "", "area": val(f, "Research area"),
         "type": val(f, "Type") or "University / academic", "link": val(f, "Profile"), "since": val(f, "Collaboration since")}
    loc = val(f, "Map location")
    if loc:
        m = re.match(r"^\s*(-?\d+(?:\.\d+)?)\s*[, ]\s*(-?\d+(?:\.\d+)?)\s*$", loc)
        if not m:
            raise ValueError("Map location should look like 37.5582, 127.0002 (latitude, longitude).")
        c["lat"], c["lng"] = float(m.group(1)), float(m.group(2))
    cs = datafile.load("collaborators", []) or []
    idx = next((i for i, x in enumerate(cs) if norm(x["name"]) == norm(name)), None)
    if idx is None:
        cs.append(c)
        msg = f"Added collaborator {name} ({inst}, {country})."
    else:
        old = cs[idx]
        if not c["lat"] and old.get("institution") == inst:
            c["lat"], c["lng"] = old.get("lat", ""), old.get("lng", "")
        cs[idx] = c
        msg = f"Updated collaborator {name}."
    datafile.save("collaborators", cs)
    return msg


def do_news(f):
    text = val(f, "Text")
    if not text:
        raise ValueError("The news text is empty.")
    t = (val(f, "Type") or "News").lower()
    ntype = {"publication": "paper", "award": "award", "new member": "member", "talk": "talk", "project": "project"}.get(t, "news")
    add_news(yyyymm(val(f, "Date")), ntype, text, val(f, "Link"))
    return "Added the news item."


def do_remove(f):
    what, key = val(f, "What"), val(f, "Exact title")
    if not key:
        raise ValueError("Please give the exact title or name.")
    k = norm(key)
    if what.startswith("Paper"):
        papers = datafile.load("papers", []) or []
        left = [p for p in papers if norm(p["title"]) != k]
        datafile.save("papers", left)
        s = datafile.load("settings", {"hidden_titles": []}) or {"hidden_titles": []}
        if k not in [norm(t) for t in s.get("hidden_titles", [])]:
            s.setdefault("hidden_titles", []).append(key)
        datafile.save("settings", s)
        return f"Hid the paper “{key}”" + (" and removed it from your list." if len(left) < len(papers) else " (it will no longer be shown even if Google Scholar lists it).")
    name, field = {"Award / activity": ("awards", "title"), "Collaborator": ("collaborators", "name"),
                   "News item": ("news", "text"), "Gallery album": ("gallery", "title")}.get(what, (None, None))
    if not name:
        raise ValueError("Please choose what to remove.")
    items = datafile.load(name, []) or []
    left = [x for x in items if norm(x.get(field) or x.get("html", "")) != k and not (name == "news" and k and k in norm(x.get(field) or x.get("html", "")))]
    if len(left) == len(items):
        raise ValueError(f"Nothing matching “{key}” was found. Please copy the title or name exactly as it appears on the website.")
    datafile.save(name, left)
    if name == "gallery":
        kept = {p["src"] for g in left for p in g.get("photos", [])} | {p["thumb"] for g in left for p in g.get("photos", [])}
        for g in items:
            for p in g.get("photos", []):
                for fp in (p["src"], p["thumb"]):
                    if fp not in kept and os.path.exists(os.path.join(datafile.ROOT, fp)):
                        os.remove(os.path.join(datafile.ROOT, fp))
    return f"Removed {len(items) - len(left)} item(s) matching “{key}”."


GALLERY_DIR = os.path.join(datafile.ROOT, "assets", "gallery")


def image_urls(text):
    urls = re.findall(r"!\[[^\]]*\]\((https?://[^)\s]+)\)", text or "")
    urls += re.findall(r"<img[^>]+src=\"(https?://[^\"]+)\"", text or "")
    seen = []
    for u in urls:
        if u not in seen:
            seen.append(u)
    return seen


def save_photos(urls, slug):
    import io, requests
    from PIL import Image, ImageOps
    os.makedirs(GALLERY_DIR, exist_ok=True)
    token = os.environ.get("GH_TOKEN", "")
    out = []
    for n, u in enumerate(urls, 1):
        headers = {"Authorization": f"Bearer {token}"} if token and "github" in u else {}
        r = requests.get(u, headers=headers, timeout=60)
        r.raise_for_status()
        try:
            im = ImageOps.exif_transpose(Image.open(io.BytesIO(r.content))).convert("RGB")
        except Exception:  # noqa: BLE001
            raise ValueError(f"Photo {n} could not be read as an image (use JPG or PNG).")
        base = f"{slug}-{n}"
        big, small = im.copy(), im.copy()
        big.thumbnail((1600, 1600))
        small.thumbnail((640, 640))
        big.save(os.path.join(GALLERY_DIR, base + ".jpg"), quality=85)
        small.save(os.path.join(GALLERY_DIR, base + "-thumb.jpg"), quality=80)
        out.append({"src": f"assets/gallery/{base}.jpg", "thumb": f"assets/gallery/{base}-thumb.jpg"})
    return out


def add_album(title, category, date, location, description, photo_text):
    urls = image_urls(photo_text)
    if not urls:
        raise ValueError("No photos were found. Drag and drop the pictures into the Photos box and wait until they finish uploading.")
    slug = (date.replace("-", "") + "-" + re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"))[:60]
    gallery = datafile.load("gallery", []) or []
    existing = next((g for g in gallery if g["title"] == title and g["date"] == date), None)
    start = len(existing["photos"]) if existing else 0
    photos = save_photos(urls, slug + (f"-{start}" if start else ""))
    if existing:
        existing["photos"] += photos
    else:
        gallery.insert(0, {"title": title, "category": category, "date": date, "location": location,
                           "description": description, "photos": photos})
    datafile.save("gallery", gallery)
    return len(photos)


def do_photos(f):
    title = val(f, "Event title")
    if not title:
        raise ValueError("The event title is empty.")
    date = yyyymm(val(f, "Date"))
    n = add_album(title, val(f, "Category") or "Other", date, val(f, "Location"), val(f, "Description"), f.get("Photos", ""))
    msg = f"Added {n} photo(s) to the Gallery album “{title}”."
    if ticked(f, "News"):
        add_news(date, "news", f"Photos: {title}" + (f", {val(f, 'Location')}" if val(f, "Location") else "") + ".", "gallery.html")
        msg += " Also posted on the News page."
    return msg


HANDLERS = {"[Paper]": do_paper, "[Award]": do_award, "[Collaborator]": do_collaborator,
            "[News]": do_news, "[Remove]": do_remove, "[Photos]": do_photos}


def detect(title, fields):
    """Which form was used: by the title tag, or else by the form's own field names (title may be edited)."""
    handler = next((h for p, h in HANDLERS.items() if title.strip().startswith(p)), None)
    if handler:
        return handler
    keys = {k.lower() for k in fields}
    has = lambda *ks: all(any(x.startswith(k.lower()) for x in keys) for k in ks)
    if has("What do you want to remove"):
        return do_remove
    if has("Paper type", "Paper title"):
        return do_paper
    if has("Event title", "Photos"):
        return do_photos
    if has("Full name", "Institution", "Country"):
        return do_collaborator
    if has("Type", "Title", "Date", "Recipient"):
        return do_award
    if has("Date", "Text") and not has("Title"):
        return do_news
    return None


def main():
    title, body = os.environ.get("ISSUE_TITLE", ""), os.environ.get("ISSUE_BODY", "")
    fields = parse(body)
    handler = detect(title, fields)
    ok = False
    if handler:
        try:
            msg, ok = handler(fields), True
        except Exception as ex:  # noqa: BLE001
            msg = f"Nothing was changed: {ex} Please fix it: create a new form, or edit this one and then click Close issue → Reopen issue."
        with open(os.environ.get("RESULT_FILE", "result.md"), "w", encoding="utf-8") as fh:
            fh.write(("✅ " if ok else "⚠️ ") + msg + ("\n\nThe website will show it in about 2 minutes." if ok else ""))
    else:
        msg = "Not a website form; nothing to do."
    gh = os.environ.get("GITHUB_OUTPUT")
    if gh:
        open(gh, "a").write(f"ok={'true' if ok else 'false'}\nform={'true' if handler else 'false'}\n")
    print(msg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
