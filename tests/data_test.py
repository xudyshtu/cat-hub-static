"""Check every published record and every compact index column against the source."""
import gzip
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build import ROOT, SITE, SORTS

source = json.loads((ROOT/'source/reactions.json').read_bytes())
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
