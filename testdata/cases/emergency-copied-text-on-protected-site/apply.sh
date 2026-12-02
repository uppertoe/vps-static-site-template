#!/usr/bin/env bash
# On a protected site, an emergency page repeats a sentence from a protected
# page, which a card must not read.
bash testdata/add-emergency-section.sh protected
printf '\nThe anaesthesia registrar on call carries the theatre coordination phone overnight.\n' >> content/handbook/malignant-hyperthermia/index.md
