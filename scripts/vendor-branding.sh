#!/usr/bin/env bash
# Copies the brand files from a media-project-branding release into the site,
# unedited, as the map below says: release path, then site path; a site path
# ending in / keeps the file's name. Their MANIFEST lines, on their site paths,
# are written to vendor/MANIFEST, so `sha256sum -c vendor/MANIFEST` checks them.
#
#   scripts/vendor-branding.sh v1.2.1               the release, through gh
#   scripts/vendor-branding.sh path/to/assets.zip   a release zip, or a local build's
#
# The script prints the source it copied from, for the commit message.
set -euo pipefail

map='
palette/palette.css                           src/styles/palette.css
palette/palette.json                          src/styles/palette.json
theme/bar.css                                 src/styles/theme/
theme/base.css                                src/styles/theme/
theme/column.css                              src/styles/theme/
theme/components.css                          src/styles/theme/
theme/doc.css                                 src/styles/theme/
theme/foot.css                                src/styles/theme/
theme/kv.css                                  src/styles/theme/
theme/guard.js                                src/styles/theme/
theme/rows.js                                 src/styles/theme/
theme/icons/wait*.svg                         src/styles/theme/icons/
fonts/woff2/*.woff2                           src/styles/fonts/woff2/
fonts/licenses/OFL-*.txt                      public/fonts/
logos/favicon/favicon.*.ico                   public/assets/favicon.ico
logos/favicon/favicon-32.*.png                public/assets/favicon-32.png
logos/favicon/favicon-180.*.png               public/assets/apple-touch-icon.png
logos/favicon/favicon-192.*.png               public/assets/icon-192.png
logos/favicon/favicon-512.*.png               public/assets/icon-512.png
logos/svg/logo-normal-chipped-color.svg       public/assets/favicon.svg
logos/svg/logo-normal-chipped-color.svg       public/assets/logo-chipped.svg
logos/svg/logo-normal-badge-pulse.svg         public/assets/logo-badge-pulse.svg
logos/svg/logo-normal-badge-spectrum.svg      public/assets/logo-badge-spectrum.svg
logos/svg/logo-qr-full-pulse.svg              public/assets/logo-qr-pulse.svg
logos/svg/logo-compact-transparent-black.svg  public/assets/logo-compact-black.svg
logos/svg/logo-wide-transparent-black.svg     public/assets/logo-wide-black.svg
logos/svg/logo-wide-transparent-color.svg     public/assets/logo-wide.svg
logos/svg/logo-wide-transparent-pulse.svg     public/assets/logo-wide-pulse.svg
'

if [ $# -ne 1 ]; then
  sed -n '7,8p' "$0" >&2
  exit 2
fi
arg=$1
repo=enterprise-r/media-project-branding
here=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

zip=$arg
if [ -f "$zip" ]; then
  source="the media-project-branding zip $zip"
else
  gh release download "$arg" -R "$repo" -p assets.zip -D "$tmp"
  zip=$tmp/assets.zip
  source="media-project-branding $arg"
fi
src=$tmp/assets
python3 -m zipfile -e "$zip" "$src"

rm -f "$here"/src/styles/fonts/woff2/*.woff2 "$here"/public/fonts/OFL-*.txt
: >"$here/vendor/MANIFEST"
while read -r from to; do
  [ -n "$from" ] || continue
  paths=$(cd "$src" && ls $from)
  for path in $paths; do
    dest=$to
    [ "${to%/}" = "$to" ] || dest=$to$(basename "$path")
    line=$(awk -v p="$path" '$2 == p' "$src/MANIFEST")
    [ -n "$line" ] || {
      echo "$path missing from MANIFEST" >&2; exit 1
    }
    cp "$src/$path" "$here/$dest"
    echo "${line%%  *}  $dest" >>"$here/vendor/MANIFEST"
  done
done <<<"$map"
(cd "$here" && sha256sum --quiet --strict -c vendor/MANIFEST)
echo "Vendor the brand files from $source"
