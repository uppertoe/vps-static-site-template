#!/usr/bin/env bash
# An emergency page written as .mdown, which the leak check would not read,
# has its text repeated on a public page.
bash testdata/add-emergency-section.sh
printf -- '---\ntitle: Theatre fire drill\n---\n\nThe theatre fire drill begins with the anaesthetist closing the oxygen supply.\n' > content/handbook/fire-drill.mdown
printf '\nThe theatre fire drill begins with the anaesthetist closing the oxygen supply.\n' >> content/guidelines/_index.md
