#!/usr/bin/env bash
# Creates the GitHub repository, issues and v1.0.0 release. Run once, by hand.
set -euo pipefail
cd "$(dirname "$0")"

repo=vinay-tr/pdf-text-torture

[ "$(gh api user --jq .login)" = vinay-tr ] || { echo "log in to gh as vinay-tr" >&2; exit 1; }
[ "$(git branch --show-current)" = main ] || { echo "switch to main" >&2; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "commit or stash your changes" >&2; exit 1; }
python3 -m unittest discover -s tests -t .

gh repo create "$repo" --public --source . --remote origin --push \
  --description "Small synthetic PDFs that break text extractors, with the text you should get"
gh repo edit "$repo" --add-topic pdf --add-topic text-extraction --add-topic test-corpus \
  --add-topic unicode --add-topic devanagari --add-topic rtl
# SECURITY.md points people at private reporting.
gh api --method PUT "repos/$repo/private-vulnerability-reporting" \
  || echo "enable private vulnerability reporting by hand in Settings" >&2

issues=$(mktemp -d)
trap 'rm -rf "$issues"' EXIT
python3 -m tools.split_issues ISSUES.md "$issues"
for title in "$issues"/*.title; do
  gh issue create --repo "$repo" --title "$(cat "$title")" \
    --body-file "${title%.title}.body" --label "good first issue"
done

gh release create v1.0.0 --repo "$repo" --target main --title v1.0.0 \
  --notes "First release: 16 cases, JSON ground truth, and a runner for any extractor command."
