#!/usr/bin/env bash
# Run as a user with triage/write on bbartling/pybog (e.g. gh auth login as bbartling).
set -euo pipefail
REPO=bbartling/pybog
DIR="$(cd "$(dirname "$0")" && pwd)"

comment() {
  local num=$1 file=$2
  gh issue comment "$num" --repo "$REPO" --body-file "$file"
}

edit_body() {
  local num=$1 file=$2
  gh issue edit "$num" --repo "$REPO" --body-file "$file"
}

label_deferred() {
  local num=$1 rationale=$2
  gh label create deferred --repo "$REPO" --description "Intentionally postponed; not in the current release train" --color d4c5f9 2>/dev/null || true
  gh issue edit "$num" --repo "$REPO" --add-label deferred
  gh issue comment "$num" --repo "$REPO" --body "**Deferred:** ${rationale}"
}

comment 127 "$DIR/comments/127-migrated-from-78.md"
comment 126 "$DIR/comments/126-migrated-from-78.md"
gh issue close 78 --repo "$REPO" --reason "not planned" --comment-file "$DIR/comments/78-superseded.md"

for n in 124 125 126 127 133 135 136 137 138 139 140; do
  comment "$n" "$DIR/comments/${n}-scope.md"
  edit_body "$n" "$DIR/bodies/issue-${n}-body.md"
done

comment 124 "$DIR/comments/124-resolution.md"
# Close when fix PRs are on develop (uncomment after merge):
# gh issue close 124 --repo "$REPO" --comment "Fixed by https://github.com/bbartling/pybog/pull/153"
# gh issue close 125 --repo "$REPO" --comment "Fixed by https://github.com/bbartling/pybog/pull/154"
# gh issue close 133 --repo "$REPO" --comment "Fixed by https://github.com/bbartling/pybog/pull/155"

label_deferred 80 "CDL→Python emitter is an alternate output target, not part of the Modelica-first verified compiler pipeline (#135)."
label_deferred 117 "WebAssembly export is research/out-of-band; Niagara handoff stays .bog + stock kitControl until a target profile exists."

echo "Triage applied. Close #124/#125/#133 after merging PRs 153–155 if not already done."