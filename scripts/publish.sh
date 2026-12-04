#!/usr/bin/env bash
set -euo pipefail
tag=$INPUT_TAG
[[ "$tag" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]
[[ "$GITHUB_REPOSITORY" =~ ^[A-Za-z0-9-]+/[A-Za-z0-9_.-]+$ ]]
git show-ref --verify --quiet "refs/tags/$tag"
git merge-base --is-ancestor "$tag^{commit}" origin/main
git checkout --detach "$tag"
[[ "v$(tr -d '\r\n' < VERSION)" == "$tag" ]]
# Rollback to an existing immutable asset must not need third-party sites.
if gh release view "$tag" --repo "$GITHUB_REPOSITORY" >/dev/null 2>&1; then
  existing=true
  python scripts/validate.py
else
  existing=false
  python scripts/validate.py --online
fi
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/release-assets" "$work/existing"
file="$work/release-assets/Shadowrocket.conf"
python scripts/build.py --output "$file" \
  --update-url "https://raw.githubusercontent.com/$GITHUB_REPOSITORY/release/Shadowrocket.conf"
(cd "$work/release-assets" && sha256sum Shadowrocket.conf > SHA256SUMS)
if "$existing"; then
  gh release download "$tag" --repo "$GITHUB_REPOSITORY" --pattern Shadowrocket.conf --dir "$work/existing"
  cmp "$file" "$work/existing/Shadowrocket.conf"
else
  gh release create "$tag" "$file" "$work/release-assets/SHA256SUMS" \
    --repo "$GITHUB_REPOSITORY" --verify-tag --title "$tag" --generate-notes
fi
git worktree add --detach "$work/stable" HEAD
trap 'git worktree remove --force "$work/stable" 2>/dev/null || true; rm -rf "$work"' EXIT
if git ls-remote --exit-code --heads origin release >/dev/null; then
  git fetch origin refs/heads/release:refs/remotes/origin/release
  git -C "$work/stable" checkout --detach origin/release
else
  git -C "$work/stable" checkout --orphan release-bootstrap
  git -C "$work/stable" rm -rf .
fi
cp "$file" "$work/stable/Shadowrocket.conf"
printf '%s\n' "$tag" > "$work/stable/VERSION"
git -C "$work/stable" add Shadowrocket.conf VERSION
if ! git -C "$work/stable" diff --cached --quiet; then
git -C "$work/stable" -c user.name='github-actions[bot]' \
  -c user.email='41898282+github-actions[bot]@users.noreply.github.com' commit -m "Set stable to $tag"
git -C "$work/stable" push origin HEAD:refs/heads/release
fi
if [[ "$(gh repo view "$GITHUB_REPOSITORY" --json isPrivate --jq .isPrivate)" == "false" ]]; then
  PYTHONPATH="$PWD/scripts" python "$RUNNER_TEMP/shadowrocket-verify.py" "https://raw.githubusercontent.com/$GITHUB_REPOSITORY/release/Shadowrocket.conf" "$file"
else
  echo "Private repository: public URL verification skipped; use manual import."
fi
