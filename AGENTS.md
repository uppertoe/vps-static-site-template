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

Each section has one of three kinds of access:

- **Public:** anyone can read the section.
- **Protected:** only the site's User role can read the section. The gateway
  gives that role to people, and can also give it to the visitors on a
  hospital network.
- **Emergency:** the site's User role can read the section, and so can
  anyone who scans a break-glass card made for the site's Emergency access
  role. Such a card opens the emergency sections and nothing else on the
  site. Staff and hospital networks with the User role read emergency
  sections as they read protected ones.

The site as a whole is public or protected, and the site has one of these
shapes:

- **Protected in full** (`access: protected`): every page needs sign-in with
  the site's User role. Search covers every page.
- **Protected with emergency sections** (`access: protected`, some sections
  emergency): a card opens the emergency sections, and every other page
  needs the User role. The build keeps the protected sections out of the
  navigation that emergency pages show. Search still covers every page, but
  the search index needs the User role, so search finds nothing for a person
  who reads an emergency page with a card.
- **Public in full** (`access: public`, every section public): anyone can
  read every page.
- **Public with sections that need sign-in** (`access: public`, some
  sections protected or emergency): the build keeps each of those sections
  out of the search index, the sitemap, the feeds and the navigation that
  public pages show. Search on this shape covers the public pages only.

A protected site cannot have public sections, and the site as a whole
cannot have emergency access. A section's access is always a whole folder
directly under `content/`, and every page and folder inside the section
follows it. A page cannot have different access from its section; move it
into a section with the access it needs.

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
  section is `protected`, unless the author has asked for emergency access
  as described below.
- The section is `public` only when its readers include people outside the
  department and the author has confirmed that nothing in it is internal.
- **If you are unsure, the section is `protected`.** Making a section public
  later is easy; taking back a page that has been public is not.

Ask about emergency access only when the author raises break-glass cards,
or says that someone without an account with the site must be able to read
a section in an emergency. Then ask these questions one at a time:

1. Who will open the section with a card? For example, a locum anaesthetist
   at night, or a nurse from another ward during a code.
2. Where will the cards be kept? A card can be lost or photographed, so
   whoever finds one can read every emergency section.
3. Does the section hold anything that should not be read by anyone with
   such a card, such as staff phone numbers, rosters or internal
   escalation?

The section is `emergency` only when a card is the way its readers will
reach it, and the author confirms that nothing in it needs to be kept from
anyone with a card. Otherwise the section stays `protected`, and anything
that a card should open moves into an emergency section of its own. An
emergency section needs a card page: add its landing page under
`card_pages` in `site.yaml`, with a label that the gateway shows when the
server owner makes a card.

Write the decision into `site.yaml` with a one-sentence reason that names
the readers, such as "Internal procedures and contact numbers that only
department staff need." Then add the section's collection to the content
editor (see "The content editor" below), run `make access` and
`make check`, and tell the author that the server owner must apply the
change before it takes effect.

### Keeping each page to its own readers

A page may show only what all of its readers may read. Public pages are read
by anyone, emergency pages by staff and by anyone with a card, and protected
pages by staff only, so the build and `make check` keep emergency and protected content
out of public files, and protected content out of the files a card can
open. You keep the rest out of the pages you write:

- A public page may link to the landing page of a protected or emergency
  section, such as `/staff/`, but never to a page inside it. The landing
  page's title is shown to everyone, so give it a neutral name such as
  "Staff resources".
- An emergency page may link to a protected section's landing page, but
  never to a page inside it. A person who follows such a link with a card is
  asked to sign in, so `make check` warns when an emergency page's text
  links to a protected section at all.
- Never copy text from a protected page into a public or emergency page, a
  menu or the home page, and never copy text from an emergency page into a
  public page.
- Never put a page inside a protected or emergency section into
  `hugo.toml`'s menus.
- Never set `build`, `sitemap`, `excludeSearch`, `noindex` or `sidebar` in
  the front matter of a page that needs sign-in. The settings in `hugo.toml`
  decide them.
- On a public site, pages in protected and emergency sections carry no tags
  or categories.
- Keep each image or file in the same folder as the page that shows it. If
  an emergency page shows an image from a protected section, a person
  reading the page with a card sees a broken image, and `make check` fails.
- On a protected site with emergency sections, a card can open the files in
  `static/images/` and the theme's style sheets and scripts, because every
  page needs them. Keep an image that a card should not see beside the
  protected page that shows it.

`make check` fails, naming the file, if a file shows the address, title or
text of a page to readers wider than the page's own, or if a page loads a
file that some of its readers cannot open.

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
`name`, `label`, `folder`, `description` and `preview_path`. The
description states the section's access; for an emergency section, write
"Emergency. Staff who have signed in can read these pages, and so can anyone
who scans a break-glass card for this site." On a public site, the
collections of protected and emergency sections offer no tags field. The
block at the top of that file is generated; never edit it.

When `cms: false`, `static/admin/` must not exist.

On a public site with protected or emergency sections, the server guards
`/admin` with the site's User role, because `config.yml` names every
section. On a protected site, `/admin` needs the User role like every other
page. A break-glass card never opens `/admin`, on any site. On a site that
is public in full, `/admin` is open; the cms-auth broker refuses anyone
without the site's role in the CMS app.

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
