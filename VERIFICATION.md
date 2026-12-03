# Verification — 2026-12-03

The original Flask process continues listening on port 5000. The independent static preview listens on port 5001. Both returned HTTP 200 after validation. No original project file was edited.

Original JSON and the independent source copy have identical SHA-256:

```
417244e76a3b53cbd2eb80f713b646f0bca3c2fbededc987ed0c8842040f06d6
```

Passed checks:

- Every field of all 157,507 chunked records and all eight compact index columns equals the source data.
- Complete static query responses equal Flask responses for first/deep/last pages, combined filters, case normalization, star aliases and empty results.
- All eight global sorting fields, ascending and descending, including last pages with null values, equal Flask results.
- All four autocomplete fields, including dependent filters, equal Flask results.
- Actual UI search, page jump, full filtered CSV and exporting the last displayed query after unsubmitted edits work.
- Horizontal energy platforms, PCHIP curves with actual TS data, straight connectors without activation energy, and mobile layout work.
- Failed index downloads show a recoverable error and succeed after retry.
- Browser network evidence contains static same-origin requests only, with zero API requests.
- Full sorted CSV contains 157,507 unique IDs; every exported field and numeric energy equals the Flask export, in the same order. JS and Python may format equivalent numeric values differently (e.g. exponent notation).

One local Chromium run, without network throttling:

| Operation | Time |
| --- | ---: |
| Cold first query including index transfer/decompression | 285 ms |
| Warm query | 6.7 ms |
| Pt / 111 query including uncached detail chunks | 34.6 ms |
| Full sorted CSV export/download | 5.78 s |

These are local measurements, not GitHub Pages latency estimates. The compressed initial index is 3.80 MiB; the complete compressed dataset including that index is 9.21 MiB. Browser RAM use is larger than transfer size.

Raw timing, network evidence and desktop/mobile screenshots are under `test-results/`. Reproduce with `tests/data_test.py`, `tests/browser_test.py` and `tests/export_test.py`. Browser tests use Playwright/Chromium; the Flask reference is required by test runners only.

GitHub Pages is configured to publish `site/` using the included workflow. Public site: https://xudyshtu.github.io/cat-hub-static/ . See the repository Actions page for deployment status.
