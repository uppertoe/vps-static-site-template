# The site's everyday commands. Each needs Hugo (extended edition) at the
# version in .hugo-version, and Python 3 with PyYAML for the checks.

HUGO ?= hugo
PYTHON ?= python3
# A build for the checks, kept out of the repository. Hugo empties it first.
CHECK_DIR ?= $(or $(TMPDIR),/tmp)/site-check-$(notdir $(CURDIR))

# The checks. The template runs its own scripts/site.py. A site runs the copy
# that .site-tool pins by the template's commit and the file's SHA-256: make
# fetches it once into a cache outside the repository and checks the SHA-256
# on every run.
SITE_TOOL_REPO := uppertoe/vps-static-site-template
SITE_TOOL_REF := $(shell sed -n 's/^ref=//p' .site-tool 2>/dev/null)
SITE_TOOL_SHA256 := $(shell sed -n 's/^sha256=//p' .site-tool 2>/dev/null)
SITE_TOOL_CACHE ?= $(or $(XDG_CACHE_HOME),$(HOME)/.cache)/vps-static-site
SITE_PY := $(if $(wildcard scripts/site.py),scripts/site.py,$(SITE_TOOL_CACHE)/site-$(SITE_TOOL_REF).py)
SITE := $(PYTHON) $(SITE_PY)

.PHONY: serve build access check snippet brands hugo-version site-tool site-tool-update

## serve: preview the site at http://localhost:1313, rebuilt as you edit.
serve: hugo-version
	$(HUGO) server --environment production --disableFastRender

## build: build the site into public/, as the server does.
build: hugo-version
	$(HUGO) --environment production --destination public --cleanDestinationDir

## access: rewrite the settings that follow from site.yaml.
access: site-tool
	$(SITE) access

## check: everything CI checks. Run it before every commit.
check: hugo-version site-tool
	$(SITE) validate
	$(HUGO) --quiet --environment production --destination "$(CHECK_DIR)" --cleanDestinationDir
	$(SITE) leaks "$(CHECK_DIR)"

## snippet: print what the server owner adds to the server repo.
snippet: site-tool
	@$(SITE) snippet

## brands: copy the brand pack's module, and vps-site-brands, into _vendor/,
## after a change to site.yaml's brand or to go.mod. Needs Go and the
## network, and a private pack's repository needs Git's GitHub sign-in.
brands: access
	@mods="$$($(SITE) brand-modules)" || exit 1; \
	$(HUGO) mod get $$mods && $(HUGO) mod tidy && $(HUGO) mod vendor || { \
	  echo "make brands could not fetch $$mods. If the pack's repository is private, run gh auth setup-git so that Git can read it with your GitHub sign-in, then run make brands again." >&2; exit 1; }

## site-tool-update: pin the newest checks from the template's main branch,
## or the commit given as REF=<full commit hash>. Commit .site-tool after.
site-tool-update:
	@old='$(SITE_TOOL_REF)'; ref='$(REF)'; \
	if [ -z "$$ref" ]; then ref="$$(git ls-remote https://github.com/$(SITE_TOOL_REPO).git refs/heads/main | cut -f1)"; fi; \
	if ! printf '%s' "$$ref" | grep -Eq '^[0-9a-f]{40}$$'; then echo "make site-tool-update needs a full commit hash of $(SITE_TOOL_REPO), not '$$ref'." >&2; exit 1; fi; \
	tmp="$$(mktemp)"; \
	if ! curl -fsSL --retry 3 -o "$$tmp" "https://raw.githubusercontent.com/$(SITE_TOOL_REPO)/$$ref/scripts/site.py"; then \
	  rm -f -- "$$tmp"; echo "make site-tool-update could not fetch scripts/site.py at $$ref." >&2; exit 1; fi; \
	sum="$$( (sha256sum "$$tmp" 2>/dev/null || shasum -a 256 "$$tmp") | cut -d' ' -f1)"; rm -f -- "$$tmp"; \
	{ echo "# The commit of $(SITE_TOOL_REPO) whose scripts/site.py runs this"; \
	  echo "# site's checks, and that file's SHA-256. make site-tool-update moves it."; \
	  echo "ref=$$ref"; echo "sha256=$$sum"; } > .site-tool; \
	echo "The checks are pinned to $$ref."; \
	if [ -n "$$old" ] && [ "$$old" != "$$ref" ]; then echo "The changes are listed at https://github.com/$(SITE_TOOL_REPO)/compare/$$old...$$ref"; fi

# Fetches the pinned checks, unless this is the template, which runs its own.
site-tool:
	@[ -f scripts/site.py ] && exit 0; \
	ref='$(SITE_TOOL_REF)'; want='$(SITE_TOOL_SHA256)'; out='$(SITE_PY)'; \
	if ! printf '%s' "$$ref" | grep -Eq '^[0-9a-f]{40}$$' || ! printf '%s' "$$want" | grep -Eq '^[0-9a-f]{64}$$'; then \
	  echo ".site-tool must hold ref=<full commit hash> and sha256=<hash>. Run make site-tool-update to write it." >&2; exit 1; fi; \
	if [ ! -f "$$out" ]; then \
	  mkdir -p "$$(dirname "$$out")"; \
	  if ! curl -fsSL --retry 3 -o "$$out.tmp" "https://raw.githubusercontent.com/$(SITE_TOOL_REPO)/$$ref/scripts/site.py"; then \
	    rm -f -- "$$out.tmp"; echo "make could not fetch the site's checks (scripts/site.py at $$ref). The first run needs the network." >&2; exit 1; fi; \
	  mv -- "$$out.tmp" "$$out"; fi; \
	have="$$( (sha256sum "$$out" 2>/dev/null || shasum -a 256 "$$out") | cut -d' ' -f1)"; \
	if [ "$$have" != "$$want" ]; then rm -f -- "$$out"; \
	  echo "The fetched checks do not match the SHA-256 in .site-tool, so make has deleted them and stopped. Run make site-tool-update only if you meant to move the pin." >&2; exit 1; fi

hugo-version:
	@want="$$(tr -d '[:space:]' < .hugo-version)"; \
	have="$$($(HUGO) version 2>/dev/null | sed -n 's/^hugo v\([0-9.]*\).*/\1/p')"; \
	hint="Install the extended edition of Hugo $$want from https://github.com/gohugoio/hugo/releases/tag/v$$want (on a Mac, the hugo_extended_$${want}_darwin-universal download; Homebrew installs whichever version is newest), or run make with HUGO=/path/to/hugo."; \
	if [ -z "$$have" ]; then echo "Hugo is not installed. $$hint" >&2; exit 1; fi; \
	if ! $(HUGO) version | grep -q extended; then echo "Hugo $$have is installed without the extended edition, which the theme needs. $$hint" >&2; exit 1; fi; \
	older="$$(printf '%s\n%s\n' "$$have" "$$want" | awk -F. '{ printf "%05d%05d%05d %s\n", $$1, $$2, $$3, $$0 }' | sort | head -n1 | cut -d' ' -f2)"; \
	if [ "$$have" != "$$want" ] && [ "$$older" = "$$have" ]; then echo "Hugo $$have is older than $$want, which the server builds with, and an older Hugo fails on the theme with errors that look like template faults, so do not edit the layouts to fix them. $$hint" >&2; exit 1; fi; \
	if [ "$$have" != "$$want" ]; then echo "Hugo $$have is installed, but the server builds with $$want. The preview may differ from the live site." >&2; fi
