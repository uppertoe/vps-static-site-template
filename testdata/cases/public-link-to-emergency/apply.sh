#!/usr/bin/env bash
# A public page links to a page inside an emergency section.
bash testdata/add-emergency-section.sh
printf '\nIn theatre, follow [the malignant hyperthermia page](/handbook/malignant-hyperthermia/).\n' >> content/guidelines/_index.md
