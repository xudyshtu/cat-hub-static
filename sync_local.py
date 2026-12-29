#!/usr/bin/env python3
"""Materialize the exact Pages dataset for the local Flask/SQLite service."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from build import load_rows


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--destination',type=Path,default=Path(__file__).resolve().parent.parent/'Cat-hub/Sync')
    args=parser.parse_args()
    target=args.destination.resolve()
    if not (target/'reaction_store.py').is_file():
        raise ValueError('Destination must be the existing Flask project directory')
    rows,version=load_rows()
    source=target/'reactions.synced.json'
    fd,name=tempfile.mkstemp(prefix='reactions.synced.',suffix='.tmp',dir=target)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as output:
            json.dump(rows,output,ensure_ascii=False,separators=(',',':'))
        os.replace(name,source)
    finally:
        Path(name).unlink(missing_ok=True)
    sys.path.insert(0,str(target))
    from reaction_store import ReactionStore
    database=source.with_suffix('.sqlite3')
    store=ReactionStore(source,database)
    store.initialize()
    connection=store.connect()
    try:
        payloads=connection.execute('SELECT payload FROM reactions ORDER BY position')
        count=0
        for expected,payload in zip(rows,payloads):
            assert json.loads(payload[0])==expected
            count+=1
        assert count==len(rows)==store.total
    finally:
        connection.close()
    (target/'reactions.synced.meta.json').write_text(json.dumps({'version':version,'total':len(rows)}))
    print(f'Synchronized {len(rows):,} complete records to {database}; version {version}')
    print('Restart the Flask service to activate the synchronized snapshot.')


if __name__=='__main__':
    main()
