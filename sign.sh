#!/usr/bin/env bash
set -euo pipefail
src=$1
ks=$2
pass=$3
out=$4
crt="$(dirname "$(realpath "$0")")/portly.crt"
mkdir -p "$out"
cd "$out"
apksigner sign --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true --ks "$ks" --ks-pass "file:$pass" --out Portly.apk "$src/Portly-release-unsigned.apk"
apksigner verify --print-certs Portly.apk
osslsigncode sign -pkcs12 "$ks" -readpass "$pass" -h sha256 -in "$src/Portly.exe" -out Portly.exe
osslsigncode verify -CAfile "$crt" -in Portly.exe
cp "$src/Portly" .
chmod +x Portly
sign_file() {
  openssl pkcs12 -in "$ks" -passin "file:$pass" -nocerts -nodes |
    openssl dgst -sha256 -sign /dev/stdin -out "$1.sig" "$1"
  openssl dgst -sha256 -verify <(openssl x509 -in "$crt" -noout -pubkey) -signature "$1.sig" "$1"
}
cp "$crt" portly.crt
sign_file Portly
tar czf Portly-Linux.tar.gz Portly Portly.sig portly.crt
sign_file Portly-Linux.tar.gz
sha256sum Portly.apk Portly.exe Portly-Linux.tar.gz Portly-Linux.tar.gz.sig > SHA256SUMS
sign_file SHA256SUMS
