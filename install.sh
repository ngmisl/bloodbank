#!/bin/sh
# Installs the newest BloodBank without building it:
#   curl -fsSL https://raw.githubusercontent.com/ngmisl/bloodbank/main/install.sh | sh
# Into ~/.local/bin, or into another folder: ... | sh -s FOLDER
# Needs Linux, curl, tar and sha256sum. No root.
set -eu

# All in one function, so that half a download does nothing.
main() {
    stop() { echo "bloodbank: $1" >&2; exit 1; }
    from=${BLOODBANK_RELEASES:-https://github.com/ngmisl/bloodbank/releases}
    [ "$(uname -s)" = Linux ] || stop "it runs on Linux only, for now"
    case $(uname -m) in
    x86_64 | amd64) cpu=x86_64 ;;
    aarch64 | arm64) cpu=arm64 ;;
    *) stop "there is no release for $(uname -m). Build it from source: https://github.com/ngmisl/bloodbank" ;;
    esac
    for p in curl tar sha256sum; do command -v "$p" >/dev/null || stop "$p is missing"; done

    dir=$(mktemp -d)
    trap 'rm -f "$dir/bloodbank" "$dir/new.tar.gz" "$dir/SHA256SUMS" "$dir/sum"; rmdir "$dir"' EXIT
    trap 'exit 130' INT TERM
    curl -fsSL --retry 2 -o "$dir/SHA256SUMS" "$from/latest/download/SHA256SUMS" || stop "the newest release could not be fetched"
    # A line is a checksum and a name, and the version is in the name.
    grep -E "^[0-9a-f]{64}  bloodbank-[0-9]+\.[0-9]+\.[0-9]+-linux-$cpu\.tar\.gz\$" "$dir/SHA256SUMS" >"$dir/sum" || stop "the release has nothing for Linux on $cpu"
    read -r sum name <"$dir/sum"
    version=${name#bloodbank-}; version=${version%%-*}
    echo "fetching BloodBank $version"
    curl -fsSL --retry 2 -o "$dir/new.tar.gz" "$from/download/v$version/$name" || stop "$name could not be fetched"
    echo "$sum  $dir/new.tar.gz" | sha256sum -c - >/dev/null 2>&1 || stop "what came is not what was released. Nothing was installed"
    tar -xzf "$dir/new.tar.gz" -C "$dir" bloodbank
    "$dir/bloodbank" install "$@"
}
main "$@"
