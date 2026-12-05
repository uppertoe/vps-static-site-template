#!/usr/bin/env bash
# init-site.sh: prove that a site made by scripts/init.sh runs the checks
# that .site-tool pins, and refuses a copy that does not match the pin.
#
#   HUGO=/path/to/hugo testdata/init-site.sh
#
# It needs the network, because make fetches the pinned scripts/site.py.
# scripts/init.sh deletes testdata/, because this tests the template.
set -euo pipefail

cd "$(dirname "$0")/.."
here="$(pwd)"
work="$(mktemp -d "${TMPDIR:-/tmp}/site-init.XXXXXX")"
trap 'rm -rf -- "$work"' EXIT
site="$work/site"
export SITE_TOOL_CACHE="$work/cache"
fail() { echo "FAIL: $*" >&2; exit 1; }

git clone -q "$here" "$site"
# Bring in uncommitted changes too, so the test covers the working tree.
# shellcheck disable=SC2016 # the inner shell expands $1 and $2
(git ls-files -z --modified --others --exclude-standard) \
  | xargs -0 -I{} sh -c 'mkdir -p "$1/$(dirname "$2")" && cp "$2" "$1/$2"' _ "$site" {}
(git ls-files -z --deleted) | (cd "$site" && xargs -0 rm -f --) || true
(cd "$site" && git add -A && git -c user.name=test -c user.email=test@example.org commit -qm "working tree" --allow-empty)

# init.sh asks GitHub whether the approver is a person. A stub gh answers
# that question, so the test needs no GitHub sign-in and names no real user.
mkdir -p "$work/bin"
printf '#!/bin/sh\necho User\n' > "$work/bin/gh"
chmod +x "$work/bin/gh"

echo "--- init.sh makes a site"
(cd "$site" && PATH="$work/bin:$(dirname "${HUGO:-hugo}"):$PATH" scripts/init.sh --slug rota-guide --host rota \
  --title "Rota guide" --domain example.org --owner example-org --repo rota-guide \
  --codeowner site-approver-example-0 --access public --cms yes --yes) > "$work/init.log" 2>&1 \
  || { cat "$work/init.log"; fail "init.sh failed"; }
[[ ! -e "$site/scripts/site.py" ]] || fail "init.sh left scripts/site.py in the site"
ref="$(sed -n 's/^ref=//p' "$site/.site-tool")"
[[ -f "$SITE_TOOL_CACHE/site-$ref.py" ]] || fail "make did not fetch the pinned checks"

echo "--- make check runs the pinned copy"
out="$(cd "$site" && make check HUGO="${HUGO:-hugo}" 2>&1)" || { echo "$out"; fail "make check failed in the new site"; }
grep -qF "$SITE_TOOL_CACHE/site-$ref.py validate" <<<"$out" || fail "make check did not run the pinned copy: $out"

echo "--- a fetched copy that does not match the pin is refused"
printf '\n# changed\n' >> "$SITE_TOOL_CACHE/site-$ref.py"
if out="$(cd "$site" && make -s access 2>&1)"; then fail "a changed copy was run"; fi
grep -qF "do not match the SHA-256" <<<"$out" || fail "unexpected message: $out"
[[ ! -e "$SITE_TOOL_CACHE/site-$ref.py" ]] || fail "the changed copy was kept"

echo "--- a pin with a wrong SHA-256 is refused"
sed -i.bak 's/^sha256=.*/sha256=0000000000000000000000000000000000000000000000000000000000000000/' "$site/.site-tool"
if out="$(cd "$site" && make -s access 2>&1)"; then fail "a copy was run against a wrong SHA-256"; fi
grep -qF "do not match the SHA-256" <<<"$out" || fail "unexpected message: $out"

echo "--- a pin that is not a full commit hash is refused"
printf 'ref=main\nsha256=%064d\n' 0 > "$site/.site-tool"
if out="$(cd "$site" && make -s access 2>&1)"; then fail "a branch name was accepted as a pin"; fi
grep -qF "full commit hash" <<<"$out" || fail "unexpected message: $out"

echo "PASS"
