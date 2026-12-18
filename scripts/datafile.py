"""Read and write the website's data files (assets/data/*.js)."""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "assets", "data")


def path(name):
    return os.path.join(DATA, name + ".js")


def load(name, default=None):
    p = path(name)
    if not os.path.exists(p):
        return default
    text = open(p, encoding="utf-8").read()
    m = re.search(r"NIVAS\.\w+\s*=\s*(.*);\s*$", text, re.S)
    return json.loads(m.group(1)) if m else default


def save(name, obj):
    os.makedirs(DATA, exist_ok=True)
    with open(path(name), "w", encoding="utf-8") as f:
        f.write("window.NIVAS = window.NIVAS || {};\nNIVAS." + name + " = " +
                json.dumps(obj, indent=1, ensure_ascii=False) + ";\n")


def norm(t):
    return re.sub(r"[^a-z0-9]", "", str(t).lower())
