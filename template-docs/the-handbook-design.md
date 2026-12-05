---
title: The Handbook design
summary: The layout every site takes, the brand packs that give it an organisation's look, and why every file is served from the site itself.
weight: 6
lastmod: 2026-12-05
---

Every site made from the template takes the same layout, called the
Handbook. A reader who knows one department site can therefore find their
way around another, and an author spends their time on the pages rather
than on the look. The layout replaces the Hextra theme's own page
templates, and authors do not restyle it page by page.

## The layout

| Part of the page | What it gives the reader |
|---|---|
| The header band | The organisation's logo and the site's name, in the brand's colours, with search beside them |
| The section menu | Every section's landing page beside every page, each with its colour and its access label, and the pages of the current section |
| The In short box | The few facts a reader needs first, at the top of a page, each with an icon and a short label |
| On this page | The headings of a long page, for moving within it |
| The foot of the page | The previous and next pages, and print, copy-link and edit actions |
| Search as you type | Results from the site's own search index, with the slash key to start a search |
| The phone menu | The section menu, search and recently viewed pages, behind one Menu button on a phone |

The section menu shows each section's access in words, so a reader knows
before following a link whether it will ask them to sign in. On a public
page, a section that needs sign-in is listed by its landing page, with a
note that its pages need sign-in. The menu never lists the pages of a section other than the current one,
because their readers may differ. An emergency section always takes the
fixed danger colour, whatever the brand.

The layout's motion is brief and stops altogether when a reader's device
asks for reduced motion.

## The brand packs

The brand packs live in the shared [brands repository](../brands/_index.md),
so that each organisation's look is defined in one place. `brand` in `site.yaml` picks the pack, and the
assistant asks the author which organisation's look the site should have.

| Pack | Organisation | Header motif | Heading font |
|---|---|---|---|
| rch | The Royal Children's Hospital Melbourne | Pinstripes | Figtree |
| mch | Monash Children's Hospital | Dots | Public Sans |
| neutral | None | Plain | The device's own fonts |

Each pack holds the organisation's logo, its colours, the colours offered to
sections in order, the coloured line under the header, one header motif and
its heading font. The colours that mark importance and danger are not part
of any pack. They are the same in every pack, so that no organisation's
palette can make an emergency look routine.

An author never copies an organisation's logo or colours into a site. The
site takes the packs as a Hugo module, kept inside the repository. Renovate
offers each new release of the brands repository as a pull request, and the
author then runs `make brands` to refresh the copy kept in the site.

## Nothing from other sites

A site made from the template loads nothing from another site: no scripts,
style sheets, fonts, images or embedded pages. The theme, the search
library, the content editor and the brand packs' fonts are all kept in the
repository, and `VENDOR.md` lists each outside file with its version and
checksum. The layout's own script runs from the site, with no inline script
or style, so it works under a strict Content Security Policy.

Because every file is kept in the repository, the site builder needs no
network during a build, and a reader's browser asks no other server for
anything while it shows a page. The theme's maths, diagram and image-zoom features fetch their
scripts from elsewhere, so they stay off, and the checks refuse any page or
layout that loads a script or style sheet from another site.
