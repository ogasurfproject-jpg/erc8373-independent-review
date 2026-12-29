# Reproducing the review

## Verify the saved results offline

From the extracted review directory, run Python 3.10 or newer.

```sh
python3 -B checks/verify.py
```

This verifies the SHA-256 manifest, recomputes the CSV from the Forge log, checks all ten order pairs, exercises the deliberately mislabelled terminal record, and checks the recorded clock and DOM samples. A successful run means the saved observations are internally consistent, including the reported mismatch. This is an unsigned local evidence bundle. File digests alone establish neither authorship nor independent timing.

## Run on a fresh checkout

Use a disposable checkout. Bash commands below start in the extracted review directory. The initial checkout and package installation require network access. The added tests use local fixtures only. Leave fork RPC variables, private credentials and optional conformance switches unset.

The review used Foundry 1.7.1, solc 0.8.28, Node 22.24.0 on Ubuntu under WSL and 22.15.0 on Windows, jsdom 26.1.0, and Python 3.12. The offline Forge commands require a cached solc 0.8.28 binary. Paths below assume a clean temporary directory and the pinned submodules in [revision.json](evidence/revision.json).

```sh
set -eu
BUNDLE="$PWD"
WORK="$(mktemp -d)"
SRC="$WORK/source"
HEAD35=c5640848bc48b12106c07ac2f2cca6b0f98f461c
git clone --no-checkout https://github.com/vijaygopalbalasa/judge-protocol.git "$SRC"
git -C "$SRC" fetch origin refs/pull/35/head
git -C "$SRC" checkout --detach "$HEAD35"
git -C "$SRC" submodule update --init --depth 1
test "$(git -C "$SRC" rev-parse HEAD)" = "$HEAD35"
for part in judge-service kit agent mcp
do
  (cd "$SRC/$part" && npm ci --ignore-scripts --no-audit --no-fund)
done
mkdir "$WORK/dom"
cp "$BUNDLE"/checks/dom/package*.json "$WORK/dom/"
(cd "$WORK/dom" && npm ci --ignore-scripts --no-audit --no-fund)
```

## New local checks

```sh
node "$BUNDLE/checks/compare-clocks.mjs" "$SRC" > "$WORK/clock.json"
node "$BUNDLE/checks/button.mjs" "$SRC" "$WORK/dom" > "$WORK/button.json"
cmp "$BUNDLE/evidence/service-ui.json" "$WORK/clock.json"
cmp "$BUNDLE/evidence/button.json" "$WORK/button.json"
cp -R "$SRC/contracts" "$WORK/contracts"
cp "$BUNDLE/checks/ReviewBoundary.t.sol" "$WORK/contracts/test/"
(cd "$WORK/contracts" && NO_COLOR=1 forge test --offline --threads 4 \
  --match-path test/ReviewBoundary.t.sol --match-test '^test_Review_' -vv) \
  > "$WORK/forge.log"
python3 -B "$BUNDLE/checks/records.py" "$WORK/forge.log" "$WORK/records.csv"
cmp "$BUNDLE/evidence/boundary.csv" "$WORK/records.csv"
```

The CSV and JSON are the comparison objects. Raw runner logs can vary in order, timing and gas. The two Node scripts pin the commit and check tracked files before executing. The clock sweep holds the simulated chain head fixed and varies job deadlines. In the six offset samples, the browser and service share the test process wall clock, offset from the simulated head. In the eight in-flight cases, only the wall clock advances after preparation. Each DOM test uses the actual page module inside jsdom, mock chain responses and the real in-process GET and POST handler. Only four second values exercise clicks. GET is a comparison probe.

`Before` means the verdict at T−1. `At` and `After` mean the verdict attempt at T and T+1 followed by a refund at the same timestamp. `RefundFirst` reverses the order at T. Token amounts are raw mock units. Blank entries denote observations that do not apply. BNB has no evaluator verdict counter in this test. The parser checks every balance and terminal record against fixed expectations. It also confirms that the two equal-time schedules agree.

### Optional failing regression check

Run this separately. On the reviewed commit it exits **1** and reports exactly 60 aligned samples where the UI offered a request that the service refused. This is the one outstanding UI finding. The default verifier above checks whether the saved observations are accurate.

```sh
node "$BUNDLE/checks/compare-clocks.mjs" "$SRC" --require-alignment > "$WORK/disagreement.json"
```

## Unmodified project tests

Run these against the original pinned checkout without the added Solidity fixture.

```sh
(cd "$SRC/contracts" && forge build --offline --sizes --threads 4)
(cd "$SRC/contracts" && forge test --offline --threads 4 --fuzz-seed 0x35)
for part in judge-service kit agent mcp
do
  (cd "$SRC/$part" && node --test --test-concurrency=4 --test-timeout=90000 'test/*.test.js')
done
(cd "$SRC" && node --test --test-concurrency=4 --test-timeout=90000 'web/test/*.test.mjs')
(cd "$SRC/rvr" && python3 -IB profiles/judge-protocol-rvr-v0/adapter.py --check)
(cd "$SRC/rvr" && python3 -IB profiles/judge-protocol-rvr-v0/test_profile.py -v)
git -C "$SRC" status --porcelain
```

The project suite counts and local raw-log digests are in [test-runs.json](evidence/test-runs.json). The bundle omits platform-specific upstream logs, dependency trees and local paths. It includes the full additional Forge log. The eight-target table is a transcription, separate from the executed tests.
