# NIVAS Lab Homepage — Prof. Hikmat Yar, Dongguk University

Static website for the Next-generation Intelligence, Vision and Autonomous Systems Laboratory (NIVAS Lab). Plain HTML/CSS, no build step needed.

## Publish on GitHub Pages

1. Create a repository on GitHub:
   - `<your-id>.github.io` → the site will be at `https://<your-id>.github.io/`
   - any other name (e.g. `ivp-lab`) → the site will be at `https://<your-id>.github.io/ivp-lab/`
2. Upload **all files in this folder** (including `.nojekyll` and the `assets/` folder) to the repository root.
3. Open **Settings → Pages**, set *Source* to **Deploy from a branch**, branch **main**, folder **/ (root)**, then Save.
4. Wait 1–2 minutes and open the URL.

## Editing

| What | Where |
|---|---|
| Pages | `index.html`, `professor.html`, `members.html`, `research.html`, `publications.html`, `news.html`, `contact.html` |
| Colors, fonts, layout | `assets/css/style.css` (colors at the top under `:root`) |
| Photos | `assets/img/` (600×750 px JPG recommended; keep the same file names to swap a photo) |

To add a publication, copy an existing `<li>…</li>` in `publications.html` and edit it.
To add a member, copy a `<div class="member-card">…</div>` block in `members.html`.

## Automatic Google Scholar metrics

`.github/workflows/update-scholar.yml` runs every day (03:17 Korea time) and can also be run by hand.
It runs `scripts/update_scholar.py`, which reads the Google Scholar profile `a98oUrsAAAAJ`, and when the
numbers have changed it updates:

- `assets/data/scholar.json` (citations, h-index, i10-index, "since" values and citations per year)
- every HTML element marked `data-scholar="..."` (home page stats, professor biography)

then commits and pushes, which republishes the site.

**Run it by hand:** repository → **Actions** → *Update Google Scholar metrics* → **Run workflow**.

**If Google Scholar blocks GitHub's servers** (the log says "HTTP 429" or "possible CAPTCHA"), add a
SerpAPI key as a fallback: create a free account at serpapi.com, copy the API key, then in the repository go to
**Settings → Secrets and variables → Actions → New repository secret**, name it `SERPAPI_KEY` and paste the key.

To show a metric anywhere else, add an element such as `<span data-scholar="i10_index">17</span>`.
Available keys: `citations`, `h_index`, `i10_index`, `citations_since`, `h_index_since`, `i10_index_since`, `updated`.
