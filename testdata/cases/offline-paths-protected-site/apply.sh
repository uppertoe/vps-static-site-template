#!/usr/bin/env bash
# On a protected site with an emergency section, a card can fetch sw.js, so
# the default list leaves out the pages directly in content/, which need
# sign-in.
bash testdata/add-emergency-section.sh protected
printf -- '---\ntitle: About\n---\n\nAbout the department.\n' > content/about.md
