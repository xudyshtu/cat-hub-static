#!/usr/bin/env python3
"""Build a standalone Pages site; only Python's standard library is required."""
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'source/reactions.json'
SITE = ROOT / 'site'
SORTS = {'reaction': 'Equation', 'reactionEnergy': 'reactionEnergy',
         'activationEnergy': 'activationEnergy', 'surface': 'surfaceComposition',
         'facet': 'facet', 'dftCode': 'dftCode', 'dftFunctional': 'dftFunctional',
         'publication': 'pubId'}
CHUNK = 128


def packed(path, value):
    raw = json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()
    path.write_bytes(gzip.compress(raw, mtime=0))


def load_rows():
    raw = SOURCE.read_bytes()
    supplement = (ROOT / 'data/reaction-additions.json').read_bytes()
    correction_bytes = (ROOT / 'data/reaction-corrections.json').read_bytes()
    corrections = json.loads(correction_bytes)
    original = json.loads(raw)
    if not set(corrections).issubset({r['id'] for r in original}):
        raise ValueError('Correction references a missing source record')
    rows = [{**r, **corrections.get(r['id'], {})} for r in original] + json.loads(supplement)
    if len({row['id'] for row in rows}) != len(rows):
        raise ValueError('Duplicate reaction IDs in source and additions')
    return rows, hashlib.sha256(raw + supplement + correction_bytes).hexdigest()[:16]


def main():
    rows, version = load_rows()
    folder = SITE / 'data' / version
    folder.mkdir(parents=True, exist_ok=True)
    columns, dictionaries = {}, {}
    for key, field in SORTS.items():
        values = [None if row.get(field) in (None, '') else
                  float(row[field]) if key.endswith('Energy') else str(row[field]).lower() for row in rows]
        if key.endswith('Energy'):
            columns[key] = values
        else:
            vocab = sorted(set(v for v in values if v is not None))
            lookup = {v: i for i, v in enumerate(vocab)}
            dictionaries[key] = vocab
            columns[key] = [lookup.get(v, -1) for v in values]
    suggestions = {}
    for kind, field in [('reactants', 'reactants'), ('products', 'products'),
                        ('surfaces', 'surfaceComposition'), ('facets', 'facet')]:
        postings = {}
        for position, row in enumerate(rows):
            if kind in ('reactants', 'products'):
                names = json.loads(row.get(field) or '{}').keys()
            else:
                names = [row[field]] if row.get(field) else []
            for name in names:
                postings.setdefault(name, []).append(position)
        suggestions[kind] = sorted(postings.items())
    packed(folder / 'index.json.gz', {'total': len(rows), 'chunkSize': CHUNK,
           'columns': columns, 'dictionaries': dictionaries, 'suggestions': suggestions})
    for start in range(0, len(rows), CHUNK):
        packed(folder / f'{start // CHUNK}.json.gz', rows[start:start + CHUNK])
    manifest = {'version': version, 'total': len(rows), 'base': f'data/{version}/'}
    (SITE / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
    html = (ROOT / 'source/index.html').read_text()
    html = html.replace("{{ url_for('static', filename='vendor/chart.umd.min.js') }}", 'static/vendor/chart.umd.min.js')
    html = html.replace("{{ url_for('static', filename='energy-profile.js') }}", 'static/energy-profile.js')
    html = html.replace('{{ total_reactions }}', f'{len(rows):,}')
    html = html.replace('ShanghaiTech Local Version', 'ShanghaiTech Public Data Explorer')
    html = html.replace('Current page returned by the server', 'Current page returned by the browser query worker')
    html = html.replace('<script>\n        let currentPage', '<script src="static/client.js"></script>\n    <script>\n        let currentPage')
    html = html.replace('await fetch(`${apiEndpoint}?${params}`', 'await staticRequest(`${apiEndpoint}?${params}`')
    html = html.replace('await fetch(`/api/search?${params}`', 'await staticRequest(`/api/search?${params}`')
    html = html.replace('await fetch(`/api/export/csv?${params}`', 'await staticRequest(`/api/export/csv?${params}`')
    html = html.replace('role="status">Loading</div>', 'role="status">Loading results… The first search downloads the query index.</div>')
    html = html.replace('Total: ', 'Public read-only snapshot · Total: ')
    (SITE / 'index.html').write_text(html, encoding='utf-8')
    (SITE / '.nojekyll').touch()
    print(f'Built {len(rows):,} records, {((len(rows)-1)//CHUNK)+1} chunks, version {version}')
    print(f'Compressed query index: {(folder / "index.json.gz").stat().st_size / 1048576:.2f} MiB')
    print(f'Total compressed data: {sum(p.stat().st_size for p in folder.iterdir()) / 1048576:.2f} MiB')


if __name__ == '__main__':
    main()
