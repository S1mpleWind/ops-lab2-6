#!/usr/bin/env bash
set -euo pipefail
out="$HOME/lab2-o2/runs/o2-vpc-confirm-20261102"
mkdir -p "$out"
date -Iseconds > "$out/host.txt"
lscpu >> "$out/host.txt"
free -m >> "$out/host.txt"
ip -br addr >> "$out/host.txt"
ip route get 192.168.0.35 >> "$out/host.txt"
sha256sum "$HOME/lab2-o2/bin/loadgen" > "$out/loadgen.sha256"
curl -fsS -m 10 'http://192.168.0.35:8080/api/export?kb=256' -o "$out/sample-response.bin"
wc -c "$out/sample-response.bin" > "$out/sample-bytes.txt"
"$HOME/lab2-o2/bin/loadgen" -url 'http://192.168.0.35:8080/api/export?kb=256' -rates 600,800,1000,1200 -step 30s -timeout 3s -max-inflight 256 -out "$out/steps.csv" 2>&1 | tee "$out/loadgen.log"
