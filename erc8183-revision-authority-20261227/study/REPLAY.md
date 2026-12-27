# Replay guide

Open [explorer.html](explorer.html) directly in a browser for a self-contained view of the recorded executions. The comparison uses embedded data and makes no requests on load.

Run commands in the extracted study directory. Python 3.12, Node.js 22, Forge 1.7.1 and the native Solidity 0.8.24 compiler were used on Windows. There are no npm or pip packages to install. The native adapter invokes `python` on PATH. Keep the original LF line endings.

## 1. Inspect with Python only

```sh
python -I -B replay.py --inspect
```

This checks the file digests, predictions, both saved sets of traces, summary and CSVs. Five in-memory controls must detect a reordered call, an incorrect balance, a missing step, a substituted trace and an omitted trace. The saved fixtures stay intact. This mode does not execute Solidity or the ReceiptOS adapter.

## 2. Rebuild the extension

```sh
python -I -B replay.py
```

Forge must be on PATH or in the default Foundry home. The runner looks for an installed Solc 0.8.24 in common SVM locations or on PATH. If needed, add `--solc /path/to/solc-0.8.24`. Solidity runs with network resolution and FFI disabled. Each run uses a fresh temporary project with a writable raw-output directory. The script generates test functions from the input schedules, compiles the extension, compares every normalized step against Python, runs the native ReceiptOS Verify adapter, and checks the saved results.

The expected summary is 5 Python tests, 319 local extension tests, 72 main traces with 692 steps, 244 additional traces with 2,444 steps and 7 reproduced RVR outcomes. The 319 count includes two fuzz properties with 128 trials each.

## 3. Include the upstream baseline

Use the unchanged [ThoughtProof Foundry-03 ZIP](https://raw.githubusercontent.com/ThoughtProof/erc8183-reference/b575643ec7b63c8b5f0d7d949ff9e3d08940c673/TP8183-B01T-Foundry-03-G5-G6-Review/TP8183-B01T-Foundry-03-G5-G6-Review.zip). Place it beside the extracted study folder or pass its absolute path.

```sh
python -I -B replay.py --archive ../TP8183-B01T-Foundry-03-G5-G6-Review.zip
```

The upstream ZIP is a separate input. Its size is 3,335,498 bytes and its SHA-256 is `e9d144f30c7faa01753043cccef6d12326ef7fff932f92f3f93c76471a921f13`. The runner verifies the archive, its 1,123 internal manifest entries, and the 72 selected baseline jobs. It extracts only the baseline project sources, license files and top-level configuration. No upstream Python code runs. The local comparator derives each first terminal transition and checks the schedule, balances, reference table and both original JSONL streams. The same command then runs the complete extension.

[Source revisions](sources.lock.json) · [Baseline comparison](results/baseline.json) · [Trace definitions](METHOD.md)

## Scope and provenance

The study is a local synthetic test. No node connection, live transaction, keys or external account are needed. The package includes the selected reference Core and OpenZeppelin files from the pinned upstream project plus their MIT notices. ReceiptOS Verify and its native RVR subset come from [ReceiptOS Verify](https://github.com/pipavlo82/receiptos-verify/tree/6271cbc93fcc2f639f0e6d9b53e55ea6804b4ba1) via the earlier [review package](https://github.com/pipavlo82/erc8373-independent-review/tree/8384709076f13f9677d462964dcb7ef461083a5c/erc8183-review-window-20261226). The respective license, NOTICE and third-party notices remain in `vendor/`. The study uses the RVR revision pinned by that adapter. This extension has no external review on record.

The local `SHA256SUMS` file covers the study files except itself. Use an independently obtained archive digest to establish the identity of the entire bundle. The runner uses the included code and checks files against the included manifest.
