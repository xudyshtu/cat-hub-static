# Catalysis-Hub static query explorer

Live site: https://xudyshtu.github.io/cat-hub-static/

Repository: https://github.com/xudyshtu/cat-hub-static

A standalone, read-only version of the existing Flask explorer. Queries run in a browser Web Worker; hosting requires only static files. The original Flask service is independent of this project.

## Preview

```bash
cd cat-hub-static
python serve.py --host 0.0.0.0 --port 5001
```

Open `http://127.0.0.1:5001/cat-hub/` on the server, or `http://SERVER_IP:5001/cat-hub/` from the campus network when TCP 5001 is allowed. The project path deliberately exercises the same relative paths as `https://USERNAME.github.io/REPOSITORY/`. Any static HTTP server can serve `site/`; Python is only a local preview tool and build tool, not a production backend. Use HTTP/HTTPS rather than opening index.html as a file.

If campus access to port 5001 times out, allow the preview port on the server (administrator privileges required):

```bash
sudo bash open_preview_port.sh
```

This adds only a runtime firewall rule in the interface's active zone. It does not change port 5000 and expires after a firewall reload or reboot.

The preview currently started by Codex records its PID in `server.pid` and logs in `server.log`. Stop this preview with `kill "$(cat server.pid)"`. This does not affect port 5000.

## Data and queries

- 157,507 complete source records, retaining original IDs, site/coverage metadata and energy precision.
- One compressed query index (~3.80 MiB), downloaded on first search. Exact species and surface/facet filters, dependent autocomplete, stable global sorting with missing values last, and pagination execute in a Worker.
- Details stored in 1,231 compressed chunks of 128 rows. Only chunks needed for the result page are downloaded, with six parallel requests and a 64-chunk memory cache.
- All compressed data totals ~9.21 MiB. This is storage/transfer size, not browser RAM usage. Browsers decompress the index and construct lookup sets in memory; actual speed depends on the device and network.
- CSV exports contain all filtered rows in the selected order, preserving the displayed query even if form inputs change. Each required chunk is fetched once per export. Full exports download the full source data and create a CSV Blob in browser memory; progress is shown.
- PCHIP energy diagrams and state platforms are reused from the existing project. Missing activation energies use a straight connector with no invented TS.
- Requires a current browser supporting Workers and DecompressionStream (Chrome, Edge, Firefox, Safari). No runtime CDN, API service, SQLite installation, or Python server is required on GitHub Pages.
- The site is a public data snapshot. Updates are published by rebuilding and deploying files; users cannot modify shared data through the website.

## Rebuild the snapshot

`source/reactions.json` is a separate copy of the original dataset, ignored by Git to avoid committing the large raw file. `source/index.html` is a copy of the original UI template. Build using the Python standard library:

```bash
python build.py
python tests/data_test.py
```

The builder writes `site/index.html`, `site/manifest.json`, and `site/data/<source-hash>/`. Versioned paths keep old and new snapshot chunks separate. Old snapshot directories may be removed before committing a new release if space is needed. The checked-in `site/static/` files contain the client adapter, worker, chart library and energy profile code. Rebuilding the data does not overwrite those scripts.

The original Flask template, JSON, database, processes and port settings are not modified.

## Publish to GitHub Pages

1. Create a GitHub repository and push this project's files, including **the entire `site/` directory and `.github/workflows/pages.yml`**. The generated site is ready for deployment; CI does not need the ignored raw dataset.
2. In the repository, open **Settings → Pages → Build and deployment → Source**, select **GitHub Actions**.
3. Push to `main`, or manually run **Publish static query site** in Actions.
4. Open the Pages URL reported by the deployment, usually `https://USERNAME.github.io/REPOSITORY/`.

Only `site/` is uploaded by the workflow; raw source data, logs, preview tools and test outputs are not published. For another branch name, adjust the workflow's push trigger. Do not deploy `source/index.html` as the homepage.

## Verification

```bash
python tests/data_test.py
```

`tests/browser_test.py` requires Playwright with Chromium, this static preview on port 5001, and the unchanged Flask reference on port 5000. It compares complete responses for filters, pagination, all eight sorting fields in both directions and dependent autocomplete, then exercises actual UI navigation, CSV downloads, energy charts, mobile layout and failed-download recovery. The browser network log must contain only static requests under the preview origin, with no `/api/` requests.

```bash
python tests/browser_test.py
```

Screenshots and evidence are saved under `test-results/` (ignored by Git). The reference Flask service is used only by the test runner, never by the static website.

See `VERIFICATION.md` for measured results. The full export check is `python tests/export_test.py`.
