"""Verify a genuinely static deployment against the untouched Flask reference."""
import csv
import io
import json
import os
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from playwright.sync_api import sync_playwright, expect

BASE = os.environ.get('BASE_URL', 'http://127.0.0.1:5001/cat-hub/')
REFERENCE = os.environ.get('REFERENCE_URL', 'http://127.0.0.1:5000')
OUT = Path('test-results')
OUT.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(args=['--no-sandbox'])
    context = browser.new_context(viewport={'width': 1440, 'height': 1100}, accept_downloads=True)
    page = context.new_page()
    errors, network = [], []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('request', lambda request: network.append(request.url))
    page.goto(BASE)
    page.evaluate('() => { window.responses = []; const original = staticRequest; staticRequest = async (...args) => { const r = await original(...args); if (args[0].startsWith("/api/search")) window.responses.push(await r.clone().json()); return r; }; }')

    def query(params, path='/api/search'):
        return page.evaluate('''async ({params, path}) => (await staticRequest(path + '?' + new URLSearchParams(params))).json()''', {'params': params, 'path': path})

    def compare(params, path='/api/search'):
        actual = query(params, path)
        expected = context.request.get(REFERENCE + path + '?' + urlencode(params)).json()
        assert actual == expected, (params, path, str(actual)[:400], str(expected)[:400])
        return actual

    data = compare({'page': 1, 'per_page': 10})
    assert data['total'] == 157507
    for params in [{'page': 1002, 'per_page': 10}, {'page': 99999, 'per_page': 50},
                   {'reactant': 'CO*'}, {'surface': 'pT', 'facet': '111'},
                   {'reactant': 'N2gas', 'product': 'Nstar', 'surface': 'Ir', 'facet': '111'},
                   {'surface': 'no-such-surface'}]:
        compare(params)
    for field in ['reaction', 'reactionEnergy', 'activationEnergy', 'surface', 'facet', 'dftCode', 'dftFunctional', 'publication']:
        for direction in ['asc', 'desc']:
            compare({'sort_by': field, 'sort_order': direction, 'page': 1, 'per_page': 50})
            compare({'sort_by': field, 'sort_order': direction, 'page': 99999, 'per_page': 50})
    print('PASS: full records, pagination, star aliases, case-insensitive filters and all 16 sort directions against Flask', flush=True)
    for kind in ['reactants', 'products', 'surfaces', 'facets']:
        for params in [{'q': '1' if kind == 'facets' else 'c'}, {'q': '', 'surface': 'Pt', 'facet': '111', 'reactant': 'CO*'}]:
            compare(params, '/api/suggestions/' + kind)
    print('PASS: autocomplete with dependent filters', flush=True)

    def search():
        count = page.evaluate('responses.length')
        page.get_by_role('button', name='Search', exact=True).click()
        page.wait_for_function('(n) => responses.length > n', arg=count)
        expect(page.locator('#loading')).to_be_hidden()
        return page.evaluate('responses.at(-1)')

    data = search()
    expect(page.locator('tr.reaction-row')).to_have_count(10)
    page.locator('#pageJumpInput').fill('1002')
    page.get_by_role('button', name='Go', exact=True).click()
    expect(page.locator('.page-info')).to_have_text('Page 1002 of 15751')
    page.locator('#surface').fill('Pt')
    page.locator('#facet').fill('111')
    data = search()
    page.locator('#surface').fill('Ag')
    with page.expect_download(timeout=120000) as download:
        page.locator('#exportButton').click()
    download.value.save_as(OUT / 'filtered.csv')
    rows = list(csv.DictReader((OUT/'filtered.csv').open()))
    expected_csv = context.request.get(REFERENCE + '/api/export/csv?surface=Pt&facet=111').text()
    expected_rows = list(csv.DictReader(io.StringIO(expected_csv)))
    for actual, expected in zip(rows, expected_rows):
        for field in actual:
            if field in ('reaction_energy', 'activation_energy') and actual[field] and expected[field]:
                assert float(actual[field]) == float(expected[field])
            else:
                assert actual[field] == expected[field], (field, actual[field], expected[field])
    assert len(rows) == len(expected_rows)
    assert len(rows) == data['total']
    print('PASS: UI search, deep page jump, complete filtered CSV and unsaved form edits', flush=True)

    page.locator('#surface').fill('Pt')
    data = search()
    missing = next(i for i, r in enumerate(data['reactions']) if r['activationEnergy'] is None)
    page.locator(f'#reaction-{missing} button').click()
    page.wait_for_function('(i) => !!document.getElementById(`chart-${i}`).chart', arg=missing)
    assert page.locator(f'#chart-{missing}').evaluate("c => c.chart.data.datasets.find(d => d.role === 'curve').data.length") == 2
    page.screenshot(path=str(OUT/'desktop.png'), full_page=True)
    # Use a global energy sort to find actual TS records.
    page.locator('#surface').fill('')
    page.locator('#facet').fill('')
    search()
    count = page.evaluate('responses.length')
    page.locator('th').filter(has_text='Activation Energy (eV)').click()
    page.wait_for_function('(n) => responses.length > n', arg=count)
    expect(page.locator('#loading')).to_be_hidden()
    page.locator('#reaction-0 button').click()
    page.wait_for_function('() => !!document.getElementById("chart-0").chart')
    assert page.locator('#chart-0').evaluate("c => c.chart.data.datasets.find(d => d.role === 'curve').data.length") > 100
    page.set_viewport_size({'width': 390, 'height': 844})
    page.screenshot(path=str(OUT/'mobile.png'), full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.locator('#surface').fill('nonexistent')
    search()
    expect(page.locator('#noResults')).to_be_visible()
    page.locator('#surface').fill('Ir')
    search()
    expect(page.locator('#resultsSection')).to_be_visible()
    print('PASS: flat platforms, straight fallback, PCHIP TS curve, mobile and empty-result recovery', flush=True)

    # A second origin prevents cached files masking a download failure.
    failure = context.new_page()
    failure.route('**/index.json.gz', lambda route: route.fulfill(status=503, body='unavailable'))
    failure.goto(BASE)
    failure.get_by_role('button', name='Search', exact=True).click()
    expect(failure.locator('#feedback')).to_contain_text('503')
    failure.unroute('**/index.json.gz')
    failure.get_by_role('button', name='Search', exact=True).click()
    expect(failure.locator('tr.reaction-row')).to_have_count(10, timeout=30000)
    assert not errors, errors
    assert all('/api/' not in url and urlsplit(url).netloc == urlsplit(BASE).netloc for url in network), network
    (OUT/'network.json').write_text(json.dumps(network, indent=2))
    print('PASS: failed index download can retry; no API requests and no external runtime dependencies', flush=True)
    browser.close()
