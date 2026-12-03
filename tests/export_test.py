"""Full sorted export and local cold/warm timing on a fresh browser context."""
import csv
import json
import time
from pathlib import Path
from urllib.request import ProxyHandler, build_opener
from playwright.sync_api import sync_playwright

OUT = Path('test-results')
OUT.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(args=['--no-sandbox'])
    context = browser.new_context(accept_downloads=True)
    page = context.new_page()
    page.goto('http://127.0.0.1:5001/cat-hub/')
    timing = page.evaluate('''async () => {
        const run = async params => {
            const start = performance.now();
            const data = await (await staticRequest('/api/search?' + new URLSearchParams(params))).json();
            return {ms: performance.now()-start, total: data.total};
        };
        return {cold: await run({}), warm: await run({}), filtered: await run({surface:'Pt', facet:'111'})};
    }''')
    started = time.monotonic()
    with page.expect_download(timeout=180000) as download:
        page.evaluate('''async () => {
            const response = await staticRequest('/api/export/csv?sort_by=reactionEnergy&sort_order=desc');
            const a = document.createElement('a');
            a.href = URL.createObjectURL(await response.blob());
            a.download = 'all-sorted.csv'; a.click();
        }''')
    download.value.save_as(OUT/'all-sorted.csv')
    timing['full_export_seconds'] = time.monotonic()-started
    with (OUT/'all-sorted.csv').open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 157507
    assert len({r['id'] for r in rows}) == 157507
    previous = float('inf')
    missing = False
    for row in rows:
        value = row['reaction_energy']
        if value == '':
            missing = True
        else:
            assert not missing
            assert float(value) <= previous
            previous = float(value)
    # Compare full content by ID; number formatting can differ between JS and Python.
    client = build_opener(ProxyHandler({}))
    with client.open('http://127.0.0.1:5000/api/export/csv?sort_by=reactionEnergy&sort_order=desc') as response:
        import io
        expected = csv.DictReader(io.TextIOWrapper(response, encoding='utf-8', newline=''))
        count = 0
        for a, b in zip(rows, expected):
            for key in a:
                if key in ('reaction_energy', 'activation_energy') and a[key] and b[key]:
                    assert float(a[key]) == float(b[key]), (key, a['id'])
                else:
                    assert a[key] == b[key], (key, a['id'])
            count += 1
        assert count == 157507
    (OUT/'timing.json').write_text(json.dumps(timing, indent=2))
    print('PASS: all 157,507 sorted export rows and all CSV fields match Flask; unique IDs and missing values last')
    print(json.dumps(timing, indent=2))
    browser.close()
