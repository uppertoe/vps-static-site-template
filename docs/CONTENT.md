# Adding pages

Every page is a Markdown file under `content/`. The folders directly under
`content/` are the site's sections, and each one is listed in `site.yaml`
with its access. AGENTS.md explains how to decide that access.

## A page

A page is a folder holding `index.md`, with any images beside it:

```
content/guidelines/fasting/
  index.md
  clear-fluids.jpg
```

`index.md` starts with its front matter:

```markdown
---
title: Fasting before an anaesthetic
weight: 1
---

Your child can eat a light meal up to six hours before the anaesthetic.
```

- `title` is shown at the top of the page, in the browser tab and in the
  navigation.
- `weight` orders pages within their section; lower numbers are listed
  first.
- `linkTitle` is an optional shorter title for the navigation.

The page's address follows its folder: the page above is served at
`/guidelines/fasting/`.

## A section

A section is a folder directly under `content/` with an `_index.md`, which
is the section's landing page:

```markdown
---
title: Guidelines
weight: 1
---

The department publishes these guidelines for families and for colleagues
at other hospitals.
```

Add the section to `site.yaml` with its access and reason, add its
collection to `static/admin/config.yml` if the site uses the content editor,
and add it to the navigation bar in `hugo.toml` if readers should find it
there. Then run `make access` and `make check`.

## Images

Put an image in the page's folder and refer to it by its file name:

```markdown
![Clear fluids include water and apple juice.](clear-fluids.jpg)
```

The build resizes the image and converts it to WebP. The text in the square
brackets describes the image for people who cannot see it; write it as a
sentence. Never include a photograph of a patient.

An image kept in another section's folder can be opened only by that
section's readers. If an emergency page shows an image from a protected
section, a person reading the page with a break-glass card sees a broken
image, and `make check` fails.

## Links

- Link to another page by its address: `[the fasting guideline](/guidelines/fasting/)`.
- A public page may link to the landing page of a protected or emergency
  section (such as `/staff/`) but never to a page inside it.
- An emergency page may link to a protected section's landing page, but
  never to a page inside it. A person who opens the page with a break-glass
  card is asked to sign in at any protected page, so keep the links on an
  emergency page to pages that a card can open.
- Files for download, such as a PDF, go in the page's folder and are linked
  by file name in the same way as images.

## The theme's building blocks

The theme (Hextra) provides callouts, cards, tabs, steps and collapsible
details as shortcodes. The content editor has a button for each. In
Markdown:

```markdown
{{< callout type="warning" >}}
  If your child is unwell on the day, call the day surgery unit before you
  leave home.
{{< /callout >}}
```

The theme's documentation at https://imfing.github.io/hextra/docs/guide/shortcodes/
lists them all. The maths, diagram and image-zoom features load scripts
from a CDN and are not available on this site.

## Previewing

`make serve` shows the site at http://localhost:1313 and rebuilds it as you
edit. `make check` runs everything CI runs; run it before every commit.
