"""Verify added CO oxidation rows, provenance, charts and CSV on any static host."""
import csv
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
BASE=os.environ.get('BASE_URL','http://127.0.0.1:5001/cat-hub/')
ROOT=Path(__file__).resolve().parents[1]
expected=[r for r in json.loads((ROOT/'data/reaction-additions.json').read_text()) if r['pubId'] != 'WangUniversal2011']
with sync_playwright() as p:
    browser=p.chromium.launch(args=['--no-sandbox'])
    page=browser.new_page(accept_downloads=True)
    page.goto(BASE,timeout=60000)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    for field,value in [('reactant','CO*'),('product','CO2gas')]:
        page.locator('#'+field).fill(value)
    page.get_by_role('button',name='Search',exact=True).click()
    expect(page.locator('#resultsCount')).to_have_text('Matching Reactions (19)',timeout=120000)
    page.locator('#perPageSelect').select_option('50')
    expect(page.locator('tr.reaction-row')).to_have_count(19,timeout=120000)
    rows=page.evaluate('allReactionsData')
    derived=[r for r in rows if r.get('dataOrigin')=='reverse-derived']
    assert sorted(derived,key=lambda r:r['id'])==sorted(expected,key=lambda r:r['id'])
    assert len([r for r in rows if not r.get('dataOrigin')])==2
    index=next(i for i,r in enumerate(rows) if r.get('sourceRecordId')=='UmVhY3Rpb246OTkx')
    assert rows[index]['reactionEnergy']==-0.74 and abs(rows[index]['activationEnergy']-1.10)<1e-12
    page.locator(f'#reaction-{index} button').click()
    expect(page.locator(f'#details-{index}')).to_contain_text('Converted from reverse reaction')
    expect(page.locator(f'#details-{index}')).to_contain_text('UmVhY3Rpb246OTkx')
    page.wait_for_function('(i)=>!!document.getElementById(`chart-${i}`).chart',arg=index)
    state=page.locator(f'#chart-{index}').evaluate("c=>c.chart.data.datasets.find(d=>d.role==='state').data")
    assert any(abs(s['y']-1.10)<1e-12 for s in state)
    with page.expect_download(timeout=120000) as download:
        page.locator('#exportButton').click()
    output=ROOT/'test-results/derived-export.csv'
    download.value.save_as(output)
    exported=list(csv.DictReader(output.open()))
    assert len(exported)==19
    assert sum(r['data_origin']=='reverse-derived' for r in exported)==17
    assert all(r['source_record_id'] and r['derivation'] for r in exported if r['data_origin']=='reverse-derived')
    page.screenshot(path=str(ROOT/'test-results/derived-desktop.png'),full_page=True)
    assert not errors,errors
    print('PASS: 19 forward results, all 17 additions and original provenance, Pd(111) energy conversion, chart and CSV')
    browser.close()
