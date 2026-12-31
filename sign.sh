#!/usr/bin/env bash
set -euo pipefail
src=$1
ks=$2
pass=$3
out=$4
crt="$(dirname "$(realpath "$0")")/portly.crt"
mkdir -p "$out"
cd "$out"
apksigner sign --ks "$ks" --ks-pass "file:$pass" --out Portly.apk "$src/Portly-release-unsigned.apk"
apksigner verify --print-certs Portly.apk
osslsigncode sign -pkcs12 "$ks" -readpass "$pass" -h sha256 -in "$src/Portly.exe" -out Portly.exe
osslsigncode verify -CAfile "$crt" -in Portly.exe
cp "$src/Portly" .
chmod +x Portly
tar czf Portly-Linux.tar.gz Portly
sha256sum Portly.apk Portly.exe Portly-Linux.tar.gz > SHA256SUMS
openssl pkcs12 -in "$ks" -passin "file:$pass" -nocerts -nodes | openssl dgst -sha256 -sign /dev/stdin -out SHA256SUMS.sig SHA256SUMS
openssl dgst -sha256 -verify <(openssl x509 -in "$crt" -noout -pubkey) -signature SHA256SUMS.sig SHA256SUMS
