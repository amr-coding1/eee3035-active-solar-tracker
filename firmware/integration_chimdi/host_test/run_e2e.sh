#!/usr/bin/env bash
# End-to-end check without a board: the board's own record/JSON code -> the
# mock ThingSpeak (tools/mock_thingspeak.py) -> the Python reference metrics
# (analysis/py/ast_metrics.py) that the dashboard and the MATLAB job must match.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
work="$(mktemp -d)"
g++ -std=c++17 -Wall -Wextra -Werror -O1 -o "$work/e2e_emit" "$here/e2e_emit.cpp"
expected="$("$work/e2e_emit" "$work")"
echo "board side: $expected"
python3 "$repo/tools/mock_thingspeak.py" --port 0 --channel 3578277:WRITEKEY: > "$work/mock.out" 2>/dev/null &
mock=$!
trap 'kill $mock 2>/dev/null || true; rm -rf "$work"' EXIT
for i in $(seq 50); do grep -q LISTENING "$work/mock.out" 2>/dev/null && break; sleep 0.1; done
url="$(sed -n 's/^LISTENING //p' "$work/mock.out")"
for b in "$work"/batch_*.json; do
  code=$(curl -s -o "$work/resp" -w '%{http_code}' -H 'Content-Type: application/json' --data-binary @"$b" "$url/channels/3578277/bulk_update.json")
  grep -q '"success":true' "$work/resp" || { echo "FAIL: $b -> HTTP $code $(cat "$work/resp")"; exit 1; }
  echo "posted $(basename "$b"): HTTP $code"
done
curl -s "$url/channels/3578277/feeds.json?results=8000&status=true" > "$work/feeds.json"
python3 - "$work/feeds.json" "$expected" "$repo/analysis/py" <<'PY'
import json, sys
sys.path.insert(0, sys.argv[3])
import ast_metrics as m
feeds = json.load(open(sys.argv[1]))["feeds"]
exp = json.loads(sys.argv[2])
entries = m.parse_feeds(feeds)
s = m.summarise(entries)
def get(k):
    return s.get(k) if isinstance(s, dict) else getattr(s, k)
print("reference:", {k: get(k) for k in ("n", "n_unique", "e_trk", "e_fix", "e_use", "g_gross", "g_net", "mae", "complete", "moves", "n_sim")})
ok = True
ok &= get("n_unique") == exp["records"]
ok &= get("n_sim") == 0          # real samples: no s=1 flag
ok &= get("complete") == 100.0   # one record per minute, no gaps
for k, ek in (("e_trk", "E_trk"), ("e_fix", "E_fix"), ("e_use", "E_use")):
    a, b = get(k), exp[ek]
    if abs(a - b) > 2e-4 * max(1.0, abs(b)):   # 0.02 %: 1-dp rounding of 120 minute means only
        print("MISMATCH", k, a, b); ok = False
statuses = sorted(set(e["state"] for e in entries))
print("states seen:", statuses)
ok &= statuses == ["MOV", "TRK"]
print("E2E", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
PY
