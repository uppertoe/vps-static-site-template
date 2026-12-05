# Putting the site on the server

The site's author prepares the repository, and the server owner adds the
site to the server. The site is live once both halves are done.

## The author

1. Create the repository from this template in the organisation that
   holds the server's sites, so that the server's shared token can read it, and run
   `scripts/init.sh` as the README describes.
2. Decide each section's access with your assistant, following AGENTS.md,
   and write the pages.
3. Run `make check`, commit, and push. CI must pass on `main`.
4. Run `make snippet` and send the output to the server owner, together with
   the names of the people who should read the pages that need sign-in and
   the people who should edit the site. For emergency sections, also say
   where each card will be kept.

## The server owner

`make snippet` prints each value below for this site. In the server repo:

1. Add the site's entry to `apps/orchestrator/sites.yaml`.
2. Add the site's webhook secret to the orchestrator's secrets, generated
   with `openssl rand -hex 32`.
3. Add the site block to `apps/orchestrator/orchestrator.caddy`.
4. If the site uses the content editor, add the repository to the cms-auth
   broker's `ALLOWED_REPOS` and `REPO_ROLES`, its address to
   `ALLOWED_ORIGINS`, and the site's role to the `scaffold-roles` marker in
   `apps/cms-auth/cms-auth.caddy`. Install the cms-auth GitHub App on the
   repository.
5. Re-render the routes with `bash scaffold/docker/render-caddy-routes.sh`,
   review the diff, and commit through a pull request. The server deploys
   the change. For emergency sections, server CI flags the new card role,
   Emergency access; approve it if its paths match the site block.
6. Add the webhook on the site's repository: the payload URL is
   `https://hooks.<domain>/webhook/<slug>`, the content type is
   `application/json`, the secret is the one from step 2, and only the push
   event is sent.
7. On the gateway's admin pages, give the site's User role to the people who
   read the pages that need sign-in, emergency sections included. For
   emergency sections, create an Emergency access card on the app's page
   for each place that keeps one, with one of the site's card pages. If the
   site uses the content editor, give each editor the site's role in the
   CMS app. On a site with sections that need sign-in, editors also need
   the site's User role to open `/admin`.

The orchestrator builds the site when it starts and on every push to the
site's branch. Its status page, `https://hooks.<domain>/status`, shows each
site's last build.

## What the server needs for this layout

Three server changes support the Handbook layout. Until each is in place,
the site still works, and the part that depends on it stays off. The first
two come with the gateway's guard catalogue from vps-scaffold-auth 8292e55
onwards, in the server's `apps/auth/auth.caddy`.

- **The `role_gate_person` guard.** A site with `signed_in` sections guards
  them with `import role_gate_person "<slug>" "user"`, which admits only a
  person who has signed in, never a hospital network or a card. If the
  server's catalogue is older than 8292e55, the route render fails on a
  snippet that uses the guard, so update the catalogue before pasting it.
- **The `X-Reader` header.** The service worker saves a page that needs
  sign-in only when the gate's response says who it admitted:
  `X-Reader: person`, `network` or `card`, with no address. On a server
  whose catalogue is older than 8292e55, the gate does not send the header,
  so no page that needs sign-in is saved on any device and "Recently
  viewed" stays empty. Public pages are saved either way.
- **The `vps_signed_out` cookie.** When the gateway sets this cookie on
  sign-out, readable by the site, the next page the device opens clears
  "Recently viewed" and the saved copies of pages that need sign-in.
  Until then they are cleared only when a hospital computer or a card next
  opens a page on that device, or when the saved copy is older than
  `offline_days`.

The site's Content Security Policy must allow its own service worker:
`worker-src 'self'`. The service worker runs at `/sw.js`, which follows the
site's access like the theme's other shared files. It handles requests to
the site itself only and never `/admin`. A gated page still carries the
gate's `Cache-Control: private, no-cache`; the service worker keeps its own
copy, separate from the browser's cache, under the rules in `site.yaml`.

## Changing access later

The author changes `site.yaml`, runs `make access` and `make check`, and
pushes. The change to the site's own pages is live after the next build,
but the server's rules change only when the server owner pastes the new
site block from `make snippet` and the server deploys it. Until then, a
section that has become protected is still served without sign-in, so the
author should not add confidential pages to it until the server owner has
confirmed the change. A new emergency section opens to cards only once the
server owner has applied the change and made the cards.
