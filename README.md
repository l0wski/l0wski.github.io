# Lowski's World

A blog about everything, or nothing?

https://l0wski.github.io

Posts are Markdown. `build.py` turns them into a static site with one dependency and no Jekyll. Pushing to `master` publishes the site.

## Add a post

Create `posts/YYYY-MM-DD-slug.md`:

```markdown
---
title: "Post title"
date: YYYY-MM-DD
---

Write the post in Markdown.
```

The filename is the URL. `posts/2026-01-15-hello.md` is published at `/2026/01/15/hello/`. The date in the front matter has to match the filename.

The about page is `about.md`. The site title, description, and footer live at the top of `build.py`.

Images go in `static/` and are linked from the site root, for example `/images/photo.jpg`.

## Build locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 build.py
python3 -m http.server -d dist 8000
```

Open http://127.0.0.1:8000.

## Deploy

`.github/workflows/pages.yml` builds the site and deploys it with GitHub Actions on every push to `master`.

Pages has to be set to **GitHub Actions** as the source: repository **Settings → Pages → Build and deployment → Source → GitHub Actions**. The repository is still on the legacy “deploy from branch” setting until that is changed.
