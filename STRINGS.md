# Wording for the owner's approval

The template's own visible wording that the owner has not yet approved.
`scripts/init.sh` removes this file from a new site.

## Access labels for members (proposed, awaiting the owner)

A site whose `site.yaml` says `readers: members`, such as a club or a
community group, shows these labels beside each section in place of the
staff wording. A site that leaves `readers` out keeps the staff wording,
which the owner approved on 2026-12-04 (apart from signed_in's, which is
proposed), and is built exactly as before.

| Access | Member wording |
|---|---|
| public | Open to everyone (the same as the staff wording) |
| protected | Members sign in |
| signed_in | Members sign in on every device |
| emergency | Members, or an access card |

The labels follow the staff labels word for word, with "members" in place of
"staff" and "device" in place of "computer", and name no organisation, so
they suit a club and a community group alike. Each sits on one line beside
the section's name in the section menu, which is 270 px wide at desktop
width; the longest, "Members sign in on every device", was measured to fit
on the neutral pack and on Sailcloth.
