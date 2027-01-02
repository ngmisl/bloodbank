---
name: bloodpress
description: Makes websites from Markdown, such as landing pages, company and product sites and docs, in any language, also from right to left. Use when the user wants a website or a page of one, or when the project has a folder with site.toml and pages/.
---

# Websites with bloodpress

`bloodpress` is always there. A folder of Markdown goes in, a finished website comes out. Next to this file are four pages
of its own guide: `write.md` (every block, with its source), `settings.md` (everything in `site.toml` and on top of a
page), `start.md` and `limits.md`. Read `write.md` and `settings.md` before you write the first page.

## The way

1. Look for a folder with `site.toml`. If there is none, `bloodpress new website` makes a small site to start from.
2. In `site.toml`, fill in `title`, `description` and `language`, and choose the four `[colours]`. `address` is where the
   site will be. If you don't know that, leave it and tell the user, because search engines and shared links need it.
3. Write `pages/index.md` and the other pages. `pages/prices.md` becomes `prices.html`, and links name it like that.
   Nothing of the starter's own text may stay.
4. `bloodpress check website` after every change. It names the file, the line and what to do. Then `bloodpress build website`.
   If something is wrong, nothing is written and the old site stays.

## What to keep in mind

- Write only facts that you have from the user or the project. Don't invent prices, customers, quotes, numbers or
  certificates. Where something is missing, leave it out and tell the user what you need.
- Pictures go into `files/`, and each needs a text that says what it shows. Nothing is loaded from other servers.
- `out/` is made anew with every build. Never edit it. Change `pages/`, `files/`, `site.toml` or your own `style.css`.
- A second language is a folder of its own, such as `pages/ar/index.md` with `language = "ar"` on top. Link the two.
- The site is files only. `mailto:`, `tel:` and links to a messenger work. A form that sends something, a login or a shop
  needs a service or a server: say so instead of drawing one that does nothing.
- Your own scripts go into `files/` and under `scripts`. Parts in Blood can be compiled to WebAssembly, see the Blood skill.
- Blood cells may write pages, but only `check` them. A build replaces all of `out/`, and inside of a cell a second one
  stops with "Invalid cross-device link". Build once, yourself, when the cells are done.
- You don't see the page. Tell the user to open `website/out/index.html` and look.

## Publishing

Only if the user asks for it, and the user does it. `bloodbank add bloodpress website --pages`, outside of the sandbox, adds
a GitHub workflow that builds and publishes the site with every push. Without it, any web server can serve `out/`.
