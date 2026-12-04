#!/usr/bin/env bash
# site.yaml names a brand pack that does not exist.
perl -pi -e 's/^brand: neutral$/brand: nope/' site.yaml
grep -q '^brand: nope' site.yaml
