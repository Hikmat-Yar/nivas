# NIVAS Lab Homepage — Prof. Hikmat Yar, Dongguk University

Website: https://nivas.dgu.ac.kr  ·  Manage page: https://nivas.dgu.ac.kr/manage.html

## Everyday use (no code)

Open **manage.html** on the website and use the buttons:

| To do this | Use |
|---|---|
| Add a paper not on Google Scholar (journal / conference / book chapter, with IF, quartile, indexing) | **Add paper** form |
| Add an award, honor, invited talk, scholarship, project or service | **Add award / activity** form |
| Add a collaborator (shown on the Collaborators page and map) | **Add collaborator** form |
| Add photos (conference, seminar, workshop, award ceremony, lab event) | **Add photos** form — drag and drop pictures |
| Post a news item | **Add news** form |
| Hide a wrong paper or remove an item | **Remove / hide item** form |
| Approve Google Scholar changes | **Review pending updates** → *Merge* (agree) or *Close* (disagree) |

A submitted form is applied automatically and the website updates in about 2 minutes. Only forms created by the
repository owner change the website. Submitting a paper or collaborator with an existing title/name updates it.

## How it works

- Content lives in `assets/data/*.js` (papers, scholar, awards, news, collaborators, gallery, settings); photos are in `assets/gallery/` and is shown by `assets/js/site.js`.
- `.github/workflows/update-scholar.yml` checks Google Scholar every night (03:17 KST) via SerpAPI
  (secret `SERPAPI_KEY`) and opens a pull request when something changed. Merging it publishes the update.
- `.github/workflows/content-manager.yml` applies the forms in `.github/ISSUE_TEMPLATE/` using `scripts/content.py`.

## One-time settings

- Settings → Actions → General → Workflow permissions: **Read and write permissions** and
  **Allow GitHub Actions to create and approve pull requests**.
- Settings → Secrets and variables → Actions: secret **SERPAPI_KEY**.
