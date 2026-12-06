#!/usr/bin/env bash
# offline_paths in site.yaml replaces the default list.
printf '\noffline_paths:\n  - /guidelines/\n' >> site.yaml
python3 scripts/site.py access >/dev/null
