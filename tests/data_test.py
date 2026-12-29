"""Check every published record and every compact index column against the source."""
import gzip
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build import ROOT, SITE, SORTS, load_rows

source, _ = load_rows()
manifest = json.loads((SITE/'manifest.json').read_text())
folder = SITE / manifest['base']
index = json.loads(gzip.decompress((folder/'index.json.gz').read_bytes()))
assert manifest['total'] == index['total'] == len(source)
size = index['chunkSize']
for start in range(0, len(source), size):
    rows = json.loads(gzip.decompress((folder/f'{start//size}.json.gz').read_bytes()))
    assert rows == source[start:start+size]
for key, field in SORTS.items():
    for position, row in enumerate(source):
        value = row.get(field)
        expected = None if value in (None, '') else float(value) if key.endswith('Energy') else str(value).lower()
        actual = index['columns'][key][position]
        if key in index['dictionaries']:
            actual = None if actual == -1 else index['dictionaries'][key][actual]
        assert actual == expected, (position, key)
print(f'PASS: all {len(source):,} published records preserve every source field and all eight index columns')

original = json.loads((ROOT/'source/reactions.json').read_bytes())
corrections = json.loads((ROOT/'data/reaction-corrections.json').read_bytes())
expected_original = [{**r, **corrections.get(r['id'], {})} for r in original]
by_id = {r['id']: r for r in expected_original}
added = json.loads((ROOT/'data/reaction-additions.json').read_bytes())
assert len(original) == 157507 and len(added) == 17 and len(source) == 157524
assert source[:len(original)] == expected_original
assert len(corrections) == 1
assert sum(a != b for a, b in zip(original, expected_original)) == 1
for row in added:
    old = by_id[row['sourceRecordId']]
    assert row['id'] not in by_id
    assert row['dataOrigin'] == 'reverse-derived'
    assert row['reactionEnergy'] == -old['reactionEnergy']
    assert row['activationEnergy'] == old['activationEnergy'] - old['reactionEnergy']
    assert row['reactants'] == old['products'] and row['products'] == old['reactants']
    assert row['pubId'] == old['pubId'] and row['sourceEquation'] == old['Equation']
print('PASS: 17 derived additions and one explicit correction; all other source records unchanged')

assert all(r['id'] != 'derived:reverse:UmVhY3Rpb246OTg1' for r in source)
