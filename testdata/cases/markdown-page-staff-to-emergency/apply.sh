#!/usr/bin/env bash
# A protected page written as .markdown, which the leak check would not
# read, has its text repeated on an emergency page.
bash testdata/add-emergency-section.sh
printf -- '---\ntitle: Theatre rota\n---\n\nThe registrar on call this week is reached through the theatre coordinator.\n' > content/staff/rota.markdown
printf '\nThe registrar on call this week is reached through the theatre coordinator.\n' >> content/handbook/malignant-hyperthermia/index.md
