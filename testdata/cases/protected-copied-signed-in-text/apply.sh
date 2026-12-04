#!/usr/bin/env bash
# A protected page copies a sentence from a signed_in page.
bash testdata/add-signed-in-section.sh protected
printf '\nThe second consultant on the emergency list swaps to the cardiac theatre on the last Friday.\n' >> content/staff/after-hours-contacts/index.md
