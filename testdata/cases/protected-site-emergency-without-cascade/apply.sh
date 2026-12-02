#!/usr/bin/env bash
# On a protected site with an emergency section, the cascade that keeps the
# protected sections out of the navigation is gone, so every emergency page
# lists the protected pages to a card.
bash testdata/add-emergency-section.sh protected
perl -ni -e 'print unless /target = \{ path = "\/staff" \}/' hugo.toml
! grep -q 'path = "/staff"' hugo.toml
