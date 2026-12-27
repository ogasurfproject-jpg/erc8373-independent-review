# ReceiptOS N3 · Two configuration checks

**Working draft for an independent reading.** This exercise has two inputs derived from KVRM-COR-003, case 02. It leaves the three published v1 cases and the v1 contracts unchanged. Its records use a separate draft schema. A reader can finish both cases offline using this document and the supplied files.

## What to return

Read each directory under `inputs/` separately. Produce one JSON object per directory using [record.schema.json](record.schema.json). Use the schema label `receiptos.n3.configuration-reading.draft1` and name each output after its directory. Keep your first reading before comparing implementations. A short note on the first stopping point in each case is useful. This packet contains no expected outputs, reference reader, executable runtime or verifier results.

## Rule order

1. Verify [SHA256SUMS](SHA256SUMS) against the extracted bytes. For each input check `evidence.json` against its three present files. Member names map to `config.json`, `receipt.json` and `registry.json`. Compare the decimal byte length and lowercase SHA-256 for each. The runtime is explicitly withheld. Report any missing or corrupt transfer separately and request a clean copy. The remaining rules assume an intact packet.
2. Copy `receiptId` from [claim.json](claim.json). Set `evidenceSetDigest` to SHA-256 of the exact bytes of this input’s `evidence.json`. Start each of the four check cells at `never_ran`, both computed identities at `null` and `selectorInvoked` at `false`. A stop below always emits a record. Leave all unvisited cells and identities unchanged.
3. First compare the SHA-256 of the **raw external configuration bytes** with the fixed profile pin `1aa7dea3e0fdfca1f30415f1d5f57acea82c5b5d9c9980364e5371bb59b133c7`. This check precedes all four cells, including when the runtime is withheld. If the pin differs, stop with `UNVERIFIABLE` and `CONFIG_PIN_MISMATCH`.
4. Next compute `computedReceiptId` using the recipe below. If `receipt_version` differs from the string `0.1`, or the computed ID differs from either the stored `receipt_id` or the claim’s `receiptId`, mark `receipt_digest` as `failed`. Stop with `REFUTED` and `RECEIPT_MISMATCH`.
5. Only a successful receipt check permits comparing the embedded configuration with the pinned configuration, including its recomputed configuration digest. This precedes registry, gate and runtime checks. If you reach this point, report the discrepancy and your intermediate values. This draft covers only the first two stopping points. It defines no later verdicts.

## Receipt identifier

Select the non-null top-level fields below from the supplied receipt. Retain nested values, including nulls, and preserve array order. Use this fixed list regardless of any list carried by the receipt.

```text
receipt_version  decision  state_snapshot  registry  runtime_config
candidates       gate_trace  verdict  execution
```

Serialize the selected object as compact JSON with keys sorted recursively, ASCII escaping, finite numbers and no trailing newline. The exact convention for these fixtures is Python’s `json.dumps(obj, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":"))`. Hash the UTF-8 bytes with SHA-256. Prefix the lowercase hexadecimal digest with `kvrx-`. Use the fields as received. Do not repair the embedded digest, alter the claim or substitute the external configuration before hashing.

For byte comparison serialize the output object the same way. The draft result fields use only strings, booleans, objects and null. The schema validates the report structure. Check the computed values separately against the actual input.

## Provenance

The [frozen package](https://github.com/pipavlo82/erc8373-independent-review/tree/1691f0d0c8f945a222712d52d5bf03c1f001c54a/nosai-kvrm-receiptos-v1-20261220) has archive SHA-256 `7d8de90fe7a00a555f98626353bc77005096aaa98cabcb566139d758fa3d8db8`. Each case changes one threshold byte in one payload and refreshes its evidence descriptor. All other payloads, the claim and runtime availability stay fixed. The evidence descriptors use the original format. The proposed reason code and the nullable computed receipt ID belong only to this draft.

KVRM fixture material is credited to Robert Price under the [MIT license](KVRM-MIT.txt). The draft rules and record layout apply only to this two-input comparison. ReceiptOS / @pipavlo82, prepared with AI assistance.
