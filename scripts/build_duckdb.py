#!/usr/bin/env python3
"""Copy the current SQLite export into DuckDB without extension downloads."""
import argparse
import collections
import pathlib
import sqlite3
import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT = ROOT / 'data/1389330685424074752/fantasy.sqlite'

def quoted(name):
    return '"' + name.replace('"', '""') + '"'

def build(source, destination):
    source = source.resolve()
    destination = destination.resolve()
    if source == destination:
        raise ValueError('Source and destination must differ')
    types = {'TEXT': 'VARCHAR', 'INTEGER': 'BIGINT', 'REAL': 'DOUBLE', 'BLOB': 'BLOB'}
    with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as src:
        src.execute('BEGIN')  # Consistent source snapshot across tables.
        tables = [r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        with duckdb.connect(str(destination)) as dst:
            dst.execute('BEGIN TRANSACTION')
            try:
                for table in tables:
                    schema = list(src.execute('PRAGMA table_info(' + quoted(table) + ')'))
                    columns = ', '.join(quoted(c[1]) + ' ' + types[c[2].upper()] for c in schema)
                    dst.execute('CREATE OR REPLACE TABLE ' + quoted(table) + ' (' + columns + ')')
                    rows = src.execute('SELECT * FROM ' + quoted(table)).fetchall()
                    if rows:
                        dst.executemany('INSERT INTO ' + quoted(table) + ' VALUES (' + ','.join('?' for _ in schema) + ')', rows)
                    actual = dst.execute('SELECT * FROM ' + quoted(table)).fetchall()
                    if collections.Counter(actual) != collections.Counter(rows):
                        raise ValueError('Data mismatch: ' + table)
                    print(f'{table}: {len(rows)} rows verified')
                dst.execute('COMMIT')
            except Exception:
                dst.execute('ROLLBACK')
                raise
    print(f'Ready: {destination}')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=pathlib.Path, default=DEFAULT)
    parser.add_argument('--output', type=pathlib.Path)
    args = parser.parse_args()
    build(args.source, args.output or args.source.with_suffix('.duckdb'))
