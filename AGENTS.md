# Rules for working on this site

This site is built by the department's server and served beside other
sites and apps, some of which hold staff and patient information. A few
rules are not negotiable. CI enforces each of them; this file explains them
so that your changes pass the first time.

Read `docs/COPY.md` before writing anything a person will read, and
`docs/CONTENT.md` before adding pages or images.

## Who may read each part of the site

`site.yaml` decides access. The server owner turns it into the server's
rules, so a change to access takes effect only when they apply it. Change
access only in `site.yaml`, never in `hugo.toml` or a page's front matter,
then run `make access` and commit both files.

The site has one of three shapes:

- **Protected in full** (`access: protected`): every page needs sign-in with
  the site's User role. Search covers every page.
- **Public in full** (`access: public`, every section public): anyone can
  read every page.
- **Public with protected sections** (`access: public`, some sections
  protected): the build keeps each protected section out of the search
  index, the sitemap, the feeds and the navigation that public pages show.
  Search on this shape covers the public pages only.

A protected section is always a whole folder directly under `content/`. A
page cannot be protected on its own inside a public section; move it into a
protected section instead.

### Deciding a section's access

Before you create a section, or when the author asks what access a section
should have, ask the author these questions one at a time and wait for each
answer. Do not answer them yourself from the content.

1. Who will read this section? For example, families, colleagues at other
   hospitals, department staff, or a named team.
2. Does the section describe how the department works internally: rosters,
   escalation steps, internal procedures, or how to reach particular
   people?
3. Does it name staff, or give phone numbers, pager numbers, email
   addresses or room locations that are not already published by the
   hospital?
4. Could anything in it identify a patient, even without a name, such as a
   case description, a photograph, or a rare combination of age, condition
   and date?
5. Would it matter if the section appeared in a search engine, or were
   forwarded outside the department?

Then decide:

- If the answer to question 4 is yes, stop. Set `patient_information: true`
  in `site.yaml` and tell the author that the server owner must decide how
  the site can go ahead. Do not write the content.
- If any answer to questions 2, 3 or 5 points to the department only, the
  section is `protected`.
- The section is `public` only when its readers include people outside the
  department and the author has confirmed that nothing in it is internal.
- **If you are unsure, the section is `protected`.** Making a section public
  later is easy; taking back a page that has been public is not.

Write the decision into `site.yaml` with a one-sentence reason that names
the readers, such as "Internal procedures and contact numbers that only
department staff need." Then add the section's collection to the content
editor (see "The content editor" below), run `make access` and
`make check`, and tell the author that the server owner must apply the
change before it takes effect.

### Keeping protected pages out of public pages

On a public site with protected sections, the build and `make check` keep
protected content out of anything a public visitor can fetch. You keep the
rest out of the pages you write:

- A public page may link to a protected section's landing page, such as
  `/staff/`, but never to a page inside it. The landing page's title is shown
  to everyone, so give it a neutral name such as "Staff resources".
- Never copy text from a protected page into a public page, a menu or the
  home page.
- Never put a page inside a protected section into `hugo.toml`'s menus.
- Never set `build`, `sitemap`, `excludeSearch`, `noindex` or `sidebar` in a
  protected page's front matter. The settings in `hugo.toml` decide them.
- Protected pages carry no tags or categories.

`make check` fails, naming the file, if a public file shows the address,
title or text of a protected page.

## The page and its files

- Never load anything from another site: no CDN scripts, styles, fonts,
  images, iframes or embeds. Every third-party file is vendored and listed
  in `VENDOR.md` with its version and checksum. The theme's maths, diagram
  and image-zoom features fetch their scripts from a CDN, so they stay off.
- Never add `resources.GetRemote`, `getJSON` or any other build-time
  download to a layout.
- Never edit `themes/hextra/`. Override a theme file by copying it to the
  same path under `layouts/`, and say at the top of the copy what changed.
- Images live beside the page that shows them, as a page bundle
  (`content/<section>/<page>/index.md` with the image in the same folder).
  `docs/CONTENT.md` shows how.
- Write plain Markdown and the theme's shortcodes. Raw HTML is allowed only
  for layout, never for scripts or styles: no `<script>`, `<style>`,
  `style=` or `on*=` attributes.

## Secrets and personal information

- The repository holds no secrets: no passwords, tokens, keys or private
  addresses. CI scans every commit.
- No patient information, ever, in any form. If an author asks for a case,
  a photograph of a patient, or a list of patients, stop and set
  `patient_information: true` as above.
- Staff names and contact details belong in a protected section, and only
  when the author confirms that the people named have agreed.

## The content editor

When `cms: true`, the content editor at `/admin` lets people edit pages in
the browser. Its settings are in `static/admin/config.yml`. Every section in
`site.yaml` needs a collection there: copy the nearest one and change its
`name`, `label`, `folder` and `preview_path`. Protected collections offer no
tags field. The block at the top of that file is generated; never edit it.

When `cms: false`, `static/admin/` must not exist.

On a site with protected sections, the server guards `/admin` like those
sections, because `config.yml` names every section. On a site that is public
in full, `/admin` is open; the cms-auth broker refuses anyone without the
site's role in the CMS app.

## Before you finish

Run `make check` and fix whatever it reports. If you changed `site.yaml`,
tell the author that the server owner needs to apply the change, and that
`make snippet` prints what they need.

## Files you must not edit

- The generated blocks at the top of `hugo.toml` and
  `static/admin/config.yml`. Run `make access` instead.
- `themes/hextra/`, `assets/js/flexsearch.bundle.min.js` and the vendored
  files in `static/admin/`, which change only with their `VENDOR.md` entry.
- `.hugo-version`, which must match the server's Hugo.
- `.github/workflows/`, unless the server owner asks.
