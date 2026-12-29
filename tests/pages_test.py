"""Smoke-test the actual public Pages deployment, without a backend."""
import csv
import io
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

BASE = os.environ.get('PAGES_URL', 'https://xudyshtu.github.io/cat-hub-static/')
OUT = Path('test-results')
OUT.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(args=['--no-sandbox'])
    context = browser.new_context(accept_downloads=True, viewport={'width':1440,'height':1100})
    page = context.new_page()
    errors, requests = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: requests.append(r.url))
    response = page.goto(BASE, timeout=60000)
    assert response.status == 200
    page.get_by_role('button', name='Search', exact=True).click()
    expect(page.locator('#resultsCount')).to_have_text('Matching Reactions (157,525)', timeout=120000)
    expect(page.locator('tr.reaction-row')).to_have_count(10)
    for field,value in {'reactant':'N2gas','product':'N*','surface':'Ir','facet':'111'}.items():
        page.locator('#'+field).fill(value)
    page.get_by_role('button', name='Search', exact=True).click()
    expect(page.locator('#appliedFilters')).to_contain_text('Surface: Ir', timeout=120000)
    rows = page.evaluate('allReactionsData')
    assert rows and all(r['surfaceComposition']=='Ir' and r['facet']=='111' for r in rows)
    count = page.evaluate('totalReactions')
    assert count == 221
    with page.expect_download(timeout=180000) as download:
        page.locator('#exportButton').click()
    download.value.save_as(OUT/'public-export.csv')
    with (OUT/'public-export.csv').open() as f:
        exported = list(csv.DictReader(f))
    assert len(exported) == count
    assert all(r['surface_composition']=='Ir' and r['facet']=='111' for r in exported)
    page.locator('#reaction-0 button').click()
    page.wait_for_function('document.getElementById("chart-0").chart != null')
    curve = page.locator('#chart-0').evaluate("c => c.chart.data.datasets.find(d=>d.role==='curve').data")
    assert len(curve)==2
    page.screenshot(path=str(OUT/'public-desktop.png'),full_page=True)
    for field in ['reactant','product','surface','facet']:
        page.locator('#'+field).fill('')
    page.get_by_role('button', name='Search', exact=True).click()
    expect(page.locator('#appliedFilters')).to_have_text('All reactions', timeout=120000)
    page.locator('th').filter(has_text='Activation Energy (eV)').click()
    expect(page.locator('th[aria-sort="ascending"]')).to_contain_text('Activation Energy', timeout=120000)
    page.locator('#reaction-0 button').click()
    page.wait_for_function('document.getElementById("chart-0").chart != null')
    assert page.locator('#chart-0').evaluate("c => c.chart.data.datasets.find(d=>d.role==='curve').data.length") > 100
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=str(OUT/'public-mobile.png'),full_page=True)
    assert not errors, errors
    assert all('/api/' not in u and urlsplit(u).netloc == urlsplit(BASE).netloc for u in requests), requests
    (OUT/'public-network.json').write_text(json.dumps(requests,indent=2))
    print('PASS: public HTTPS page, all 157,525 records, 221-row combined search/export, both energy chart modes, mobile and no backend requests')
    browser.close()
