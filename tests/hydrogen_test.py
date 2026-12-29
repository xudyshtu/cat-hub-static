"""Check the requested Pd(111) correction and its paired derived reverse reaction."""
import csv
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
BASE=os.environ.get('BASE_URL','http://127.0.0.1:5001/cat-hub/')
ROOT=Path(__file__).resolve().parents[1]
SOURCE_ID='UmVhY3Rpb246MTAwMA=='
with sync_playwright() as p:
    browser=p.chromium.launch(args=['--no-sandbox'])
    page=browser.new_page(accept_downloads=True)
    page.goto(BASE,timeout=60000)
    for forward in (False,True):
        reactant,product=('Hstar','H2gas') if forward else ('H2gas','Hstar')
        params={'reactant':reactant,'product':product,'surface':'Pd','facet':'111','per_page':500}
        data=page.evaluate('''async p=>(await staticRequest('/api/search?'+new URLSearchParams(p))).json()''',params)
        key=('derived:reverse:' if forward else '')+SOURCE_ID
        row=next(r for r in data['reactions'] if r['id']==key)
        assert row['pubId']=='WangUniversal2011' and row['dftCode']=='DACAPO' and row['dftFunctional']=='RPBE'
        import json
        assert json.loads(row['reactants'])==({'Hstar':2} if forward else {'H2gas':1,'star':2})
        assert json.loads(row['products'])==({'H2gas':1,'star':2} if forward else {'Hstar':2})
        assert abs(row['reactionEnergy']-(0.79 if forward else -0.79))<1e-12
        assert abs(row['activationEnergy']-(0.91 if forward else 0.12))<1e-12
        for field,value in {'reactant':reactant,'product':product,'surface':'Pd','facet':'111'}.items():
            page.locator('#'+field).fill(value)
        page.get_by_role('button',name='Search',exact=True).click()
        expect(page.locator('#loading')).to_be_hidden(timeout=120000)
        page.locator('#perPageSelect').select_option('50')
        page.wait_for_function('(id)=>allReactionsData.some(r=>r.id===id)',arg=key,timeout=120000)
        index=page.evaluate('(id)=>allReactionsData.findIndex(r=>r.id===id)',key)
        expect(page.locator(f'#reaction-{index}')).to_contain_text('Derived' if forward else 'Corrected')
        page.locator(f'#reaction-{index} button').click()
        expect(page.locator(f'#details-{index}')).to_contain_text('Stoichiometry corrected as requested')
        page.wait_for_function('(i)=>!!document.getElementById(`chart-${i}`).chart',arg=index)
        states=page.locator(f'#chart-{index}').evaluate("c=>c.chart.data.datasets.find(d=>d.role==='state').data")
        assert any(abs(s['y']-row['activationEnergy'])<1e-12 for s in states)
        with page.expect_download(timeout=120000) as download:
            page.locator('#exportButton').click()
        file=ROOT/'test-results'/('hydrogen-desorption.csv' if forward else 'hydrogen-dissociation.csv')
        download.value.save_as(file)
        records=list(csv.DictReader(file.open()))
        exported=next(r for r in records if r['id']==key)
        assert exported['equation']==('2H* -> H2(g) + 2*' if forward else 'H2(g) + 2* -> 2H*')
        assert exported['correction_note'] and exported['source_record_id']==SOURCE_ID
    print('PASS: corrected H2 dissociation and derived hydrogen desorption; balanced coefficients, energies, provenance, charts and CSV')
    browser.close()
