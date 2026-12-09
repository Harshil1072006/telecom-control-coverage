# Telecom Control Coverage

AI-assisted portfolio demo using fictional data. Ties documented fictional assurance requirements to dated evidence; distinguishes excess evidence from coverage gaps.

## Demo output

![Terminal output from the extended telecom-control-coverage example](docs/terminal-preview.png)

Captured from the extended synthetic fixture. The [full JSON output](verification/extended.output.json) is clickable and copyable.

## Run

Requires Python 3.10 or newer. No packages, credentials, or network access required.

```bash
python3 main.py examples/demo.json
python3 -m unittest discover -v
```

The command takes one JSON document and writes one deterministic JSON report. Malformed input exits 2 and does not emit a misleading success report.

## Design and fixture

Each control has named must-have evidence kinds and an age limit. Each evidence item names its control, evidence kind, decision status and collection time. For one explicit as-of date, the reviewer separates stale, future-dated, and unapproved items from usable evidence, reports missing evidence kinds by control, and lists references to nonexistent controls separately. Coverage counts controls, not attachments. In the fixture, one control is covered, one has only stale evidence, and a third evidence record is orphaned.

## Limits

The controls and evidence are fictional. This report is not a certificate, a review of actual telecom equipment, or a claim of compliance with published requirements.

## Extended scenario

```bash
python3 main.py examples/extended.json
```

Explicit revisions carry effective and retired timestamps with half-open intervals. Overlap is a schema error, rather than a hidden precedence rule. Evidence links to exact requirement revision and criterion. The newest assertion for a given source is authoritative even if it subsequently expires or is withdrawn; older assertions do not resurface. Matching-time opposing assertions remain visible as conflicts. Each criterion requires a configured number of distinct positive sources, and any valid negative vote is reported. The output separates unused historical revisions, expired items, superseded assertions, and orphan IDs. The fixture includes a conflicting decision, an expiring assertion, and newer evidence from another source.

Expiration at an explicit expiry time is exclusive; age against ttl_days is inclusive. Source independence is inferred only from distinct source IDs. The tool does not verify evidence authenticity, interpret actual standards, or automatically declare organizational compliance.

## Reproduce the results

Run `python3 main.py examples/extended.json` to replay the extended case. Compare the output with [the captured result](verification/extended.output.json). Run `python3 verification/replay.py` to verify both fixtures against the captured output. The [verification record](verification/result.json) records fixture and output hashes.
