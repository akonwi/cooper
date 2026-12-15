#!/usr/bin/env bash
set -euo pipefail

destination="${1:?Installation directory required}"
mkdir -p "$destination"
destination="$(cd "$destination" && pwd)"
site="$(cd "$(dirname "$0")/.." && pwd)"
version="$(sed -nE 's/^dope = \{.*tag = "(v[0-9]+\.[0-9]+\.[0-9]+)".*/\1/p' "$site/ard.toml")"
[[ "$version" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]

# Build the release tag, as dope's own Pages workflow does.
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$version" \
  https://github.com/akonwi/dope.git "$scratch/dope"
(cd "$scratch/dope/cmd/dope" && go build -o "$destination/dope" .)
reported="$("$destination/dope" version)"
printf '%s\n' "$reported"
[[ "$reported" == "dope ${version#v} "* ]]
