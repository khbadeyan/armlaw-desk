#!/bin/zsh
# Updates ArmLawDesk from GitHub without touching your local memos, briefs, or library.
cd "${0:A:h}" || exit 1
git pull --ff-only
echo ""
echo "ArmLawDesk is up to date. Press Return to close."
read -r
