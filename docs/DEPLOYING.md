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
   the names of the people who should read the protected pages and the
   people who should edit the site.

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
   review the diff, and commit. The server deploys the change.
6. Add the webhook on the site's repository: the payload URL is
   `https://hooks.<domain>/webhook/<slug>`, the content type is
   `application/json`, the secret is the one from step 2, and only the push
   event is sent.
7. On the gateway's admin pages, give the site's User role to the people who
   read the protected pages. If the site uses the content editor, give each
   editor the site's role in the CMS app. On a site with protected sections,
   editors also need the site's User role, because `/admin` takes the same
   guard as the protected sections.

The orchestrator builds the site when it starts and on every push to the
site's branch. Its status page, `https://hooks.<domain>/status`, shows each
site's last build.

## Changing access later

The author changes `site.yaml`, runs `make access` and `make check`, and
pushes. The change to the site's own pages is live after the next build,
but the server's rules change only when the server owner pastes the new
site block from `make snippet` and the server deploys it. Until then, a
section that has become protected is still served without sign-in, so the
author should not add confidential pages to it until the server owner has
confirmed the change.
