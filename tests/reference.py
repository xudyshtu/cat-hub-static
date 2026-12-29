"""Independent Python reference for the augmented data snapshot."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
CORRECTIONS = json.loads((ROOT/'data/reaction-corrections.json').read_bytes())
ROWS = [{**r, **CORRECTIONS.get(r['id'], {})} for r in json.loads((ROOT/'source/reactions.json').read_bytes())] + json.loads((ROOT/'data/reaction-additions.json').read_bytes())
SORTS = {'reaction':'Equation','reactionEnergy':'reactionEnergy','activationEnergy':'activationEnergy','surface':'surfaceComposition','facet':'facet','dftCode':'dftCode','dftFunctional':'dftFunctional','publication':'pubId'}
KINDS = {'reactants':'reactant','products':'product','surfaces':'surface','facets':'facet'}
EXPORT = {'id':'id','equation':'Equation','reaction_energy':'reactionEnergy','activation_energy':'activationEnergy','surface_composition':'surfaceComposition','facet':'facet','sites':'sites','coverages':'coverages','reactants':'reactants','products':'products','dft_code':'dftCode','dft_functional':'dftFunctional','username':'username','pub_id':'pubId','textsearch':'textsearch','data_origin':'dataOrigin','source_record_id':'sourceRecordId','derivation':'derivation','correction_note':'correctionNote'}


def filtered(params, ignore=None):
    def keep(row):
        for field in ('reactant','product','surface','facet'):
            value = str(params.get(field,'')).strip().lower()
            if not value or field == ignore:
                continue
            if field in ('reactant','product'):
                if value.replace('*','star') not in [k.lower() for k in json.loads(row[field+'s'] or '{}')]:
                    return False
            elif str(row.get('surfaceComposition' if field=='surface' else field) or '').lower() != value:
                return False
        return True
    return [row for row in ROWS if keep(row)]


def ordered(params):
    rows = filtered(params)
    if params.get('sort_by'):
        field = SORTS[params['sort_by']]
        present = [r for r in rows if r.get(field) not in (None,'')]
        missing = [r for r in rows if r.get(field) in (None,'')]
        rows = sorted(present, key=lambda r: r[field] if field.endswith('Energy') else str(r[field]).lower(), reverse=params.get('sort_order')=='desc') + missing
    return rows


def response(params, path='/api/search'):
    if '/suggestions/' in path:
        kind = path.rsplit('/',1)[-1]
        field = KINDS[kind]
        rows = filtered(params, field)
        values = set()
        for row in rows:
            if kind in ('reactants','products'):
                values.update(json.loads(row.get(kind) or '{}'))
            elif row.get('surfaceComposition' if field=='surface' else field):
                values.add(row['surfaceComposition' if field=='surface' else field])
        q = params.get('q','').strip().lower()
        if kind in ('reactants','products'):
            q = q.replace('*','star')
        return [v for v in sorted(values) if q in v.lower()][:50]
    rows = ordered(params)
    per_page = int(params.get('per_page',50))
    total_pages = (len(rows)+per_page-1)//per_page
    page = min(max(1,int(params.get('page',1))),max(1,total_pages))
    return {'reactions':rows[(page-1)*per_page:page*per_page], 'total':len(rows),'total_pages':total_pages,'page':page,'per_page':per_page}
