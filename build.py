#!/usr/bin/env python3
"""Build the static site into dist/. One dependency: the markdown package."""

from __future__ import annotations

import html
import re
import shutil
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
POSTS_DIR = ROOT / "posts"
STATIC_DIR = ROOT / "static"

SITE = {
    "title": "Lowski's World",
    "description": "A blog about everything, or nothing?",
    "url": "https://l0wski.github.io",
    "author": "l0wski",
    "github": "https://github.com/l0wski",
    "footer": "Built with ♥ in TX",
}

POST_NAME = re.compile(r"\A(\d{4})-(\d{2})-(\d{2})-([a-z0-9-]+)\.md\Z")
FRONT_MATTER = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", re.S)
PARAGRAPH = re.compile(r"<p>.*?</p>", re.S)

MD = markdown.Markdown(extensions=["extra", "smarty"], output_format="html5")


def render_md(text: str) -> str:
    MD.reset()
    return MD.convert(text).strip()


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")


def parse_source(text: str) -> tuple[dict[str, str], str]:
    match = FRONT_MATTER.match(text)
    if not match:
        return {}, text
    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip().strip("\"'")
    return meta, match.group(2).lstrip("\n")


def normalize(text: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    for fancy, plain in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(fancy, plain)
    return re.sub(r"\s+", " ", text).strip()


def plain_text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def esc_attr(text: str) -> str:
    return html.escape(text, quote=True).replace("&#x27;", "'")


def clip(text: str, limit: int = 160) -> str:
    text = plain_text(text)
    if len(text) <= limit:
        return text
    shortened = text[:limit].rsplit(" ", 1)[0].rstrip(".,;:")
    return f"{shortened}…"


def first_paragraph(body_html: str) -> str:
    match = PARAGRAPH.search(body_html)
    return match.group(0) if match else ""


def format_date(day: date) -> str:
    return f"{day.strftime('%B')} {day.day}, {day.year}"


def reading_time(source_text: str) -> str:
    words = len(re.findall(r"\S+", source_text))
    minutes = max(1, round(words / 200))
    return f"{minutes} min read"


BRAND_MARK = (
    '<svg class="brand-mark" viewBox="0 0 32 32" width="22" height="22" aria-hidden="true">'
    '<rect x="1" y="1" width="30" height="30" rx="7" fill="#0f172a" stroke="#334155" stroke-width="1.5"/>'
    '<path d="M8.5 8.5h3.2v12h6.6v3H8.5z" fill="#f1f5f9"/>'
    '<circle cx="22" cy="22" r="1.8" fill="#38bdf8"/>'
    "</svg>"
)

ARROW_RIGHT = (
    '<svg class="icon-arrow" viewBox="0 0 16 16" width="14" height="14" fill="none" aria-hidden="true">'
    '<path d="M3.5 8h9m0 0-3.5-3.5M12.5 8 9 11.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
    "</svg>"
)

ARROW_LEFT = (
    '<svg class="icon-arrow-left" viewBox="0 0 16 16" width="14" height="14" fill="none" aria-hidden="true">'
    '<path d="M12.5 8h-9m0 0L7 4.5M3.5 8 7 11.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
    "</svg>"
)

ARROW_UP_RIGHT = (
    '<svg class="icon-external" viewBox="0 0 16 16" width="13" height="13" fill="none" aria-hidden="true">'
    '<path d="M5 11 11 5m0 0H6.25M11 5v4.75" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
    "</svg>"
)


@dataclass(frozen=True)
class Post:
    title: str
    day: date
    slug: str
    body_html: str
    source_text: str

    @property
    def url(self) -> str:
        return f"/{self.day:%Y/%m/%d}/{self.slug}/"


def load_posts() -> list[Post]:
    if not POSTS_DIR.is_dir():
        raise SystemExit(f"Missing posts directory: {POSTS_DIR}")
    posts: list[Post] = []
    paths = sorted(POSTS_DIR.glob("*.md"))
    if not paths:
        raise SystemExit(f"No posts found in {POSTS_DIR}")
    for path in paths:
        match = POST_NAME.match(path.name)
        if not match:
            raise SystemExit(f"{path.name} must be named YYYY-MM-DD-slug.md")
        year, month, day, slug = match.groups()
        written = date(int(year), int(month), int(day))
        meta, body = parse_source(read_text(path))
        if "date" in meta and date.fromisoformat(meta["date"][:10]) != written:
            raise SystemExit(f"{path.name}: front matter date does not match the filename")
        title = meta.get("title") or slug.replace("-", " ")
        posts.append(Post(title, written, slug, render_md(body), body.strip()))
    posts.sort(key=lambda post: post.day, reverse=True)
    return posts


def document(title: str, description: str, canonical: str, body: str, current: str | None) -> str:
    home = ' aria-current="page"' if current == "home" else ""
    about = ' aria-current="page"' if current == "about" else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0b111b">
<title>{esc(title)}</title>
<meta name="description" content="{esc_attr(clip(description))}">
<link rel="canonical" href="{esc_attr(canonical)}">
<link rel="alternate" type="application/atom+xml" title="{esc_attr(SITE["title"])}" href="/feed.xml">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/style.css">
</head>
<body>
<a class="skip" href="#content">Skip to content</a>
<header class="site-header">
<div class="shell header-inner">
<a class="brand" href="/">{BRAND_MARK}<span>{esc(SITE["author"])}</span></a>
<nav class="site-nav" aria-label="Primary">
<a href="/"{home}>Home</a>
<a href="/about/"{about}>About</a>
<a href="{esc_attr(SITE["github"])}" rel="noopener noreferrer">GitHub{ARROW_UP_RIGHT}</a>
</nav>
</div>
</header>
<main id="content" class="site-main">
<div class="shell">
{body}
</div>
</main>
<footer class="site-footer">
<div class="shell footer-inner">
<p class="footer-note">{esc(SITE["footer"])}</p>
<p class="footer-links">
<a href="{esc_attr(SITE["github"])}" rel="noopener noreferrer">GitHub{ARROW_UP_RIGHT}</a>
<a href="/feed.xml">Feed</a>
</p>
</div>
</footer>
</body>
</html>
"""


def home_page(posts: list[Post]) -> str:
    domain = SITE["url"].removeprefix("https://").removeprefix("http://")
    count_label = f"{len(posts)} post" if len(posts) == 1 else f"{len(posts)} posts"
    articles = []
    for post in posts:
        articles.append(
            "\n".join([
                '<article class="post-card">',
                (
                    f'<p class="meta"><time datetime="{post.day.isoformat()}">{format_date(post.day)}</time>'
                    f'<span class="meta-sep" aria-hidden="true">·</span>'
                    f"<span>{reading_time(post.source_text)}</span></p>"
                ),
                f'<h2><a href="{post.url}">{esc(post.title)}</a></h2>',
                first_paragraph(post.body_html),
                f'<p class="card-actions"><a class="more" href="{post.url}">Read more{ARROW_RIGHT}</a></p>',
                "</article>",
            ])
        )
    body = "\n".join([
        '<section class="hero">',
        f'<p class="eyebrow"><span class="eyebrow-dot" aria-hidden="true"></span>{esc(domain)}</p>',
        f'<h1>{esc(SITE["title"])}</h1>',
        f'<p class="tagline">{esc(SITE["description"])}</p>',
        "</section>",
        '<section aria-labelledby="posts-heading">',
        '<div class="section-head">',
        '<h2 id="posts-heading" class="section-label">Posts</h2>',
        f'<div class="section-meta"><span>{count_label}</span><span aria-hidden="true">·</span><a href="/feed.xml">Atom feed</a></div>',
        "</div>",
        '<div class="post-list">',
        "\n".join(articles),
        "</div>",
        "</section>",
    ])
    return document(SITE["title"], SITE["description"], SITE["url"] + "/", body, "home")


def post_page(post: Post) -> str:
    body = "\n".join([
        f'<a class="back-link" href="/">{ARROW_LEFT}All posts</a>',
        "<article>",
        '<header class="article-header">',
        (
            f'<p class="meta"><time datetime="{post.day.isoformat()}">{format_date(post.day)}</time>'
            f'<span class="meta-sep" aria-hidden="true">·</span>'
            f"<span>{reading_time(post.source_text)}</span></p>"
        ),
        f"<h1>{esc(post.title)}</h1>",
        "</header>",
        f'<div class="content">\n{post.body_html}\n</div>',
        f'<div class="article-footer"><a class="back-link" href="/">{ARROW_LEFT}Back to all posts</a></div>',
        "</article>",
    ])
    title = f"{post.title} - {SITE['title']}"
    description = plain_text(first_paragraph(post.body_html)) or SITE["description"]
    return document(title, description, SITE["url"] + post.url, body, None)


def about_page() -> tuple[str, str]:
    path = ROOT / "about.md"
    if not path.is_file():
        raise SystemExit("Missing about.md")
    meta, body = parse_source(read_text(path))
    rendered = render_md(body)
    title = meta.get("title") or "About"
    page = document(
        f"{title} - {SITE['title']}",
        plain_text(first_paragraph(rendered)) or SITE["description"],
        SITE["url"] + "/about/",
        f'<article class="page-surface content">\n{rendered}\n</article>',
        "about",
    )
    return page, body.strip()


def not_found_page() -> str:
    body = "\n".join([
        '<article class="page-surface content">',
        '<p class="status-badge">404</p>',
        "<h1>Page not found</h1>",
        '<p>That page is not here. Head back to the <a href="/">home page</a>.</p>',
        "</article>",
    ])
    return document(f"Page not found - {SITE['title']}", SITE["description"], SITE["url"] + "/404.html", body, None)


def atom_feed(posts: list[Post]) -> str:
    updated = f"{posts[0].day.isoformat()}T00:00:00Z"
    entries = []
    for post in posts:
        content = post.body_html.replace("]]>", "]]]]><![CDATA[>")
        entries.append(
            "\n".join([
                "<entry>",
                f"<title>{esc(post.title)}</title>",
                f'<link href="{SITE["url"]}{post.url}" rel="alternate" type="text/html"/>',
                f"<id>{SITE['url']}{post.url.rstrip('/')}</id>",
                f"<published>{post.day.isoformat()}T00:00:00Z</published>",
                f"<updated>{post.day.isoformat()}T00:00:00Z</updated>",
                f"<author><name>{esc(SITE['author'])}</name></author>",
                f'<content type="html"><![CDATA[{content}]]></content>',
                "</entry>",
            ])
        )
    return "\n".join([
        '<?xml version="1.0" encoding="utf-8"?>',
        '<feed xmlns="http://www.w3.org/2005/Atom">',
        f"<title>{esc(SITE['title'])}</title>",
        f"<subtitle>{esc(SITE['description'])}</subtitle>",
        f'<link href="{SITE["url"]}/feed.xml" rel="self" type="application/atom+xml"/>',
        f'<link href="{SITE["url"]}/" rel="alternate" type="text/html"/>',
        f"<id>{SITE['url']}/feed.xml</id>",
        f"<updated>{updated}</updated>",
        f"<author><name>{esc(SITE['author'])}</name></author>",
        *entries,
        "</feed>",
        "",
    ])


def sitemap(posts: list[Post]) -> str:
    urls = [f"<url><loc>{SITE['url']}/</loc></url>", f"<url><loc>{SITE['url']}/about/</loc></url>"]
    for post in posts:
        urls.append(
            f"<url><loc>{SITE['url']}{post.url}</loc><lastmod>{post.day.isoformat()}</lastmod></url>"
        )
    body = "\n".join(urls)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{body}\n"
        "</urlset>\n"
    )


def write(relative: str, text: str) -> None:
    path = DIST / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(relative)


def prose_lines(text: str) -> list[str]:
    lines = []
    for line in text.splitlines():
        line = re.sub(r"^#{1,6}\s*", "", line).strip()
        if line:
            lines.append(normalize(line))
    return lines


def check(posts: list[Post], pages: dict[str, str], about_source: str) -> None:
    home = normalize(pages["index.html"])
    about = normalize(pages["about/index.html"])
    if SITE["title"] not in home or SITE["description"] not in home:
        raise SystemExit("Home page is missing the site title or description")
    if not prose_lines(about_source) or any(line not in about for line in prose_lines(about_source)):
        raise SystemExit("About page is missing its source text")
    for post in posts:
        page = pages[f"{post.day:%Y/%m/%d}/{post.slug}/index.html"]
        visible = normalize(page)
        if any(line not in visible for line in prose_lines(post.source_text)):
            raise SystemExit(f"Post did not render: {post.url}")
        if post.title not in visible:
            raise SystemExit(f"Post title did not render: {post.url}")
        if post.url not in pages["index.html"] or post.title not in pages["index.html"]:
            raise SystemExit(f"Home page is missing {post.url}")
        if "{%" in page:
            raise SystemExit(f"Template tags left in {post.url}")


def main() -> None:
    posts = load_posts()
    about_html, about_source = about_page()
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(STATIC_DIR, DIST)
    pages = {
        "index.html": home_page(posts),
        "about/index.html": about_html,
        "404.html": not_found_page(),
    }
    for post in posts:
        pages[f"{post.day:%Y/%m/%d}/{post.slug}/index.html"] = post_page(post)
    check(posts, pages, about_source)
    for relative, text in pages.items():
        write(relative, text)
    write("feed.xml", atom_feed(posts))
    write("sitemap.xml", sitemap(posts))
    write("robots.txt", f"Sitemap: {SITE['url']}/sitemap.xml\n")
    (DIST / ".nojekyll").touch()
    print(f"Built {len(posts)} post(s) into {DIST}")


if __name__ == "__main__":
    main()
