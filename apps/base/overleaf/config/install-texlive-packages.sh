#!/bin/sh
#
# Installs texlive-packages.txt into TEXMFHOME, on Overleaf's volume, where its compiles find
# them. From the TeX Live snapshot of the day the image's TeX Live was installed (a newer tlmgr
# there would refuse to install), with tlmgr's user mode. Run before every Overleaf start
# (deployment.yaml): it does nothing unless the list, the snapshot or the image's tlmgr changed.
#
# The new tree is built beside the old one and swapped in once complete. A failed install keeps
# the old one and Overleaf starts anyway; it's tried again at the next start.

set -u

repository=https://texlive.info/tlnet-archive/2026/08/27/tlnet
packages=$(grep -v -e '^#' -e '^$' /texlive/texlive-packages.txt)
wanted=$(printf '%s\n%s\n%s\n' "$repository" "$(tlmgr --version)" "$packages" | sha256sum | cut -d ' ' -f 1)

if [ "$(cat "$TEXMFHOME/.installed" 2> /dev/null)" = "$wanted" ]; then
  exit 0
fi

new="$TEXMFHOME.new"
rm -rf "$new"
# shellcheck disable=SC2086 # one package per word
if tlmgr --usertree "$new" init-usertree \
  && tlmgr --usermode --usertree "$new" --repository "$repository" install $packages; then
  echo "$wanted" > "$new/.installed"
  rm -rf "$TEXMFHOME"
  mv "$new" "$TEXMFHOME"
else
  echo "TeX Live packages not installed, Overleaf starts with the ones it had" >&2
  rm -rf "$new"
fi
