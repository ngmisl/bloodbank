#!/bin/sh
# Builds `bloodbank` with everything it carries: sh build.sh [OUT]
#
# Needs Blood, git and a C compiler. Fetches the newest version of each part from its own repository:
#   the Blood team's tools   https://github.com/anomalyco/blood, at the version of the installed Blood
#   blood_pdf, blood_ocr     https://github.com/ngmisl/blood-pdf, https://github.com/ngmisl/blood-ocr
#   bloodpress               https://github.com/ngmisl/bloodpress
#   the Blood skill          from the installed Blood
#   the Blood playbook       https://github.com/ngmisl/awesome-blood
# Builds again only what has changed. `sh build.sh --bare [OUT]` builds without all that, for work on the program.
# `sh build.sh --release [OUT]` builds for others: for every processor of this kind, and without the C library of this
# system, so that it runs on any Linux. Needs musl-dev too.
set -eu
cd "$(dirname "$0")"
here=$(pwd)
bare=no; release=false; target=""
case ${1:-} in
--bare) bare=yes; shift ;;
--release) release=true; target="--target $(uname -m)-unknown-linux-musl"; export BLOOD_CPU=generic; shift ;;
esac
out=${1:-$here/bloodbank}
case $out in /*) ;; *) out=$here/$out ;; esac
mkdir -p .build
# The packages of Blood belong to the installed Blood, whichever it is.
blood pkg update >.build/pkg.log 2>&1 || { cat .build/pkg.log; exit 1; }
# shellcheck disable=SC2086
blood build bloodbank.main $target -o .build/bare >.build/bare.log 2>&1 || { cat .build/bare.log; exit 1; }
if [ $bare = yes ]; then cp .build/bare "$out"; echo "built $out, without its tools"; exit 0; fi

version=$(blood --version | grep -o '[0-9][0-9.]*[0-9]' | head -1)
mkdir -p .build/src .build/done .build/pack/bin .build/pack/skills .build/pack/notices

# get NAME URL BRANCH: the newest state of a repository.
get() {
    if [ -d ".build/src/$1" ]; then
        git -C ".build/src/$1" fetch -q --depth 1 origin "$3"
        git -C ".build/src/$1" checkout -q --detach FETCH_HEAD
    else git clone -q -c advice.detachedHead=false --depth 1 --branch "$3" "$2" ".build/src/$1"; fi
}
if [ "$(cat .build/done/team 2>/dev/null || true)" != "$version" ]; then
    # Only its tools and packages, as a workspace of their own: the compiler is not needed.
    [ -d .build/src/blood ] && rm -r .build/src/blood
    git clone -q -c advice.detachedHead=false --depth 1 --branch "v$version" --filter=blob:none --sparse https://github.com/anomalyco/blood .build/src/blood
    git -C .build/src/blood sparse-checkout set apps pkg
    [ -f .build/src/blood/package.blood ] && rm .build/src/blood/package.blood
    echo 'Workspace { members: ["apps/*", "pkg/**"] }' >.build/src/blood/workspace.blood
    echo "$version" >.build/done/team
fi
get blood-pdf https://github.com/ngmisl/blood-pdf main &
get blood-ocr https://github.com/ngmisl/blood-ocr main &
get bloodpress https://github.com/ngmisl/bloodpress main &
get awesome-blood https://github.com/ngmisl/awesome-blood master &
wait
for r in blood-pdf blood-ocr bloodpress awesome-blood; do [ -f ".build/src/$r/README.md" ] || { echo "$r could not be fetched"; exit 1; }; done

# tool NAME ENTRY REPOSITORY: builds one, unless that state of it is built already.
# shellcheck disable=SC2086
tool() {
    state="$version$target $(git -C ".build/src/$3" rev-parse HEAD)"
    if [ "$(cat ".build/done/$1" 2>/dev/null || true)" = "$state" ] && [ -x ".build/pack/bin/$1" ]; then return 0; fi
    if (cd ".build/src/$3" && blood build "$2" $target -o "$here/.build/pack/bin/$1") >".build/$1.log" 2>&1; then echo "$state" >".build/done/$1"; echo "  $1"
    else echo "$1 could not be built:"; cat ".build/$1.log"; return 1; fi
}
echo "building what bloodbank carries, with Blood $version"
(cd .build/src/blood-pdf && blood pkg update >/dev/null 2>&1) || true
(cd .build/src/blood-ocr && blood pkg update >/dev/null 2>&1) || true
(cd .build/src/bloodpress && blood pkg update >/dev/null 2>&1) || true
set -- "bgrep bgrep.main blood" "bfd bfd.main blood" "bdu bdu.main blood" "bjq bjq.main blood" "bawk bawk2.main blood" "btoml btoml.main blood" \
    "bcsv bcsv.main blood" "bdiff bdiff.main blood" "bmd bmd.main blood" "blood-sd blood_sd.main blood" "blood-loc blood_loc.main blood" \
    "bsqlite bsqlitecli.main blood" "blood_pdf blood_pdf.main blood-pdf" "blood_ocr blood_ocr.main blood-ocr" \
    "bloodpress bloodpress.main bloodpress"
# Three at a time.
while [ $# -gt 0 ]; do
    jobs=""
    for k in 1 2 3; do
        if [ $# -gt 0 ]; then
            # shellcheck disable=SC2086
            tool $1 & jobs="$jobs $!"
            shift
        fi
    done
    for j in $jobs; do wait "$j"; done
done

toolchain=$(dirname "$(readlink -f "$(command -v blood)")")
for d in "$toolchain" "$HOME/.blood/default"; do if [ -f "$d/share/skill/SKILL.md" ]; then toolchain=$d; break; fi; done
[ -f "$toolchain/share/skill/SKILL.md" ] || { echo "the Blood skill is missing: $toolchain/share/skill"; exit 1; }
[ -d .build/pack/skills/blood ] && rm -r .build/pack/skills/blood
[ -d .build/pack/skills/blood-playbook ] && rm -r .build/pack/skills/blood-playbook
mkdir .build/pack/skills/blood-playbook
cp -R "$toolchain/share/skill" .build/pack/skills/blood
[ -d "$toolchain/share/guide" ] && cp -R "$toolchain/share/guide" .build/pack/skills/blood/guide
{
    printf '%s\n' '---' 'name: blood-playbook' \
        'description: What building with Blood taught us. Use before choosing Blood for something, when Blood refuses code or crashes and its own skill does not explain it, for SQLite, networks, CI or versions with Blood, and to look up which projects, tools and test results exist.' \
        '---' '' 'Next to this file, so nothing has to be fetched: `playbook.md` (when to use Blood and when not), `AGENTS.md` (gotchas that cost us time, with what to do), `index.md` (status, tools, projects, results).' ''
    cat .build/src/awesome-blood/skill.md
} >.build/pack/skills/blood-playbook/SKILL.md
for f in playbook.md AGENTS.md index.md LICENSE; do cp ".build/src/awesome-blood/$f" .build/pack/skills/blood-playbook/; done
# How to make websites, with the guide of bloodpress itself.
mkdir -p .build/pack/skills/bloodpress
cp press/SKILL.md .build/pack/skills/bloodpress/
for f in start write settings limits; do cp ".build/src/bloodpress/examples/bloodpress/pages/$f.md" .build/pack/skills/bloodpress/; done
mkdir -p .build/pack/clojure
cp clojure/bank.clj .build/pack/clojure/
cp LICENSE THIRD_PARTY.md .build/pack/notices/
cp .build/src/awesome-blood/LICENSE .build/pack/notices/awesome-blood-LICENSE
cp .build/src/blood/LICENSE .build/pack/notices/blood-LICENSE
cp .build/src/blood/THIRD-PARTY-NOTICES.md .build/pack/notices/blood-THIRD-PARTY-NOTICES.md
cp .build/src/blood-pdf/LICENSE .build/pack/notices/blood-pdf-LICENSE
cp .build/src/blood-pdf/THIRD_PARTY.md .build/pack/notices/blood-pdf-THIRD_PARTY.md
cp .build/src/bloodpress/LICENSE .build/pack/notices/bloodpress-LICENSE
for f in LICENSE LICENSE-APACHE THIRD_PARTY.md; do cp ".build/src/blood-ocr/$f" ".build/pack/notices/blood-ocr-$f"; done
if [ $release = true ]; then cp /usr/share/doc/musl-dev/copyright .build/pack/notices/musl-copyright; fi

# Which one this is. The number stands in package.blood and nowhere else. A `+` means: with changes that are not committed.
number=$(sed -n 's/^ *version: "\([0-9.]*\)".*/\1/p' package.blood | head -1)
commit=$(git rev-parse --short=7 HEAD 2>/dev/null || true)
[ -z "$(git status --porcelain --untracked-files=no 2>/dev/null)" ] || commit="$commit+"
printf '{"version":"%s","commit":"%s","blood":"%s","release":%s}\n' "$number" "$commit" "$version" $release >.build/pack/version

.build/bare pack .build/pack "$out"
echo "built $out. To run it in every folder: $out install"
