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
