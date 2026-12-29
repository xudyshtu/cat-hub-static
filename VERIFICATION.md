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

## CO oxidation additions

The augmented snapshot contains 157,524 records: the unchanged 157,507 source records plus 17 explicitly marked reverse-derived CO oxidation records. The additions are committed in `data/reaction-additions.json`. Original raw JSON SHA-256 remains unchanged.

Each new row swaps source reactants/products, negates the reaction energy, and sets forward activation energy to reverse activation energy minus reverse reaction energy, assuming the same end states, reference and transition state. The source ID, source equation, publication and conversion explanation remain available. Empty surface sites follow the source's omitted-site notation.

Verification passed for all original records, all 17 formulas/provenance links, all eight index columns, all 16 sort directions including nulls, dependent suggestions, navigation, failure recovery, mobile charts and full export of 157,524 unique IDs. The independent Python reference now includes the supplemental records. A numeric sorting bug uncovered by the appended non-null values was corrected so absent energies remain last.

`tests/derived_test.py` verifies all 19 forward CO oxidation results (2 source + 17 derived), provenance in details and CSV, and the Pd(111) example with reaction energy −0.74 eV and forward activation energy 1.10 eV. It can run against local or public hosting using `BASE_URL`.

## Pd(111) hydrogen stoichiometry correction and reverse record

Source record `UmVhY3Rpb246MTAwMA==` (`WangUniversal2011`, Pd(111), DACAPO/RPBE) is overlaid with the user-requested balanced stoichiometry `H2(g) + 2* -> 2H*`. The original malformed equation and the correction explanation are retained; source energy −0.79 eV and barrier 0.12 eV are unchanged. The immutable source file is not rewritten.

One paired reverse-derived record is added: `2H* -> H2(g) + 2*`, energy +0.79 eV, barrier 0.91 eV. The snapshot now contains 157,525 records (18 derived additions and one explicit stoichiometry correction among the 157,507 source records).

All-data integrity checks verify that only the specified source record is overlaid and all 18 additions retain their provenance. `tests/hydrogen_test.py` validates both reaction directions, exact coefficients, energies, visible Corrected/Derived labels, provenance, TS charts and CSV fields. Full browser regression and complete sorted export of all 157,525 unique IDs also passed.

## Ni(111) removal, UI export removal and local synchronization

The derived Ni(111) CO oxidation row `derived:reverse:UmVhY3Rpb246OTg1` is removed. There are 18 forward CO oxidation results and 157,524 total records. CSV buttons and their click handlers are removed from both web interfaces. The source CO2 dissociation row remains a distinct original-direction record.

`sync_local.py` materializes the exact effective Pages snapshot (including correction and additions) to the local Flask project and builds its separate indexed SQLite database. All 157,524 complete payloads were compared against the Pages input rows. The local default selects the synchronized snapshot on subsequent restarts. Original raw JSON and the former SQLite file remain available.

Before switching port 5000, a candidate service on 5002 matched the Python reference for total counts, removed Ni(111) forward search, all forward CO oxidation, both Pd hydrogen directions and activation-energy sorting with missing values last. Static browser tests passed for the remaining derived rows, hydrogen correction, charts, pagination, autocomplete, mobile and download-failure recovery. UI tests now require the CSV button to be absent.
