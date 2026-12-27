# ReceiptOS N3 · Independent configuration reading

[Download the packet](ReceiptOS-N3-Configuration-Reading-20261227.zip?raw=true) · [Rules](packet/README.md) · [Record schema](packet/record.schema.json) · [Input A](packet/inputs/A) · [Input B](packet/inputs/B)

This packet is for the [follow-up in TSUNAGI #69](https://github.com/ogasurfproject-jpg/tsunagi/issues/69#issuecomment-8127683147). It asks where a reader should stop and what it should record when one configuration value changes. A silent stop would leave an observer unable to tell a deliberate refusal from a crash.

## How to take part

1. Download the ZIP and check its [SHA-256](ReceiptOS-N3-Configuration-Reading-20261227.zip.sha256). After extraction, check the twelve entries in [SHA256SUMS](packet/SHA256SUMS).
2. Read the rules offline. Use the same [claim](packet/claim.json) for both inputs. Derive one record per input, keeping the inputs separate.
3. Save your first reading of each case and the step at which you stopped. Compare readings only after that.

The packet contains the exact input bytes, a proposed rule order and a draft record schema. It omits expected records and executable readers. The two cases were discussed in advance. This is an independent reading with that prior context.

## Version boundary

The [three original v1 cases](https://github.com/pipavlo82/erc8373-independent-review/tree/1691f0d0c8f945a222712d52d5bf03c1f001c54a/nosai-kvrm-receiptos-v1-20261220) remain frozen. This draft covers only these two additional inputs. It leaves the published v1 readers, record format and results unchanged.

| File | SHA-256 |
| --- | --- |
| ZIP | `fa087b58abae81734dbcf3ff2025d9a82622b1907389279db4eacc5627b92be5` |
| Rules | `c731c94c8328acd331ca67f581eb662cd477b3d6aab003dbfe72a3cd38ca77d4` |
| Record schema | `ae2af84d0b29a1563ffb91c096f1fa0f2895ae38d03310b76d3d023659dcc2b8` |
| SHA256SUMS | `0942caacbb86936287b54efe6246d8a0e1712781f0fbe1a57d5911eb200be0be` |
