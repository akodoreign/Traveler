"""Reseat the mine trees after generating M472 and borders.

Run with --apply after rebuilding the terrain and vegetation catalogs.
Source tuples intentionally identify each original tree, not ordinal rows.
"""
from pathlib import Path
import argparse
import json


MAPLE = 'traveler_diorama_maple'
FIELD = (
    (MAPLE, (27.37, 2.027, 17.80), (27.14, 2.027, 17.12)),
    (MAPLE, (33.52, 2.027, 16.17), (32.40, 7.133, 18.24)),
    (MAPLE, (30.27, 2.027, 14.56), (29.69, 2.027, 14.37)),
    (MAPLE, (42.67, 2.027, 17.20), (42.67, 2.027, 16.25)),
)
RIDGE = (
    ('bdt_maple_own', (24.12, 7.23, 35.66), (24.12, 7.132, 35.66)),
    ('bdt_pine_own', (69.06, 4.59, 36.74), (69.06, 5.19, 36.74)),
    ('bdt_pine_own', (-9.29, 3.80, 5.89), (-9.29, 3.625, 5.89)),
    ('bdt_maple_own', (57.06, 2.50, 30.94), (57.06, 2.57, 30.94)),
    ('bdt_pine_own', (100.75, 3.59, 26.60), (100.75, 3.445, 26.60)),
    ('bdt_pine_own', (25.53, 6.06, 21.03), (25.56, 6.603, 21.80)),
    ('bdt_maple_own', (27.40, 6.48, 24.73), (27.40, 6.71, 24.73)),
    ('bdt_maple_own', (64.67, 6.18, 27.62), (64.67, 6.575, 27.62)),
)


def seat(rows, moves):
    for species, old, new in moves:
        matches = [row for row in rows if row[0] == species and tuple(row[1:4]) in (old, new)]
        if len(matches) != 1:
            raise ValueError(f'Check tree on M472 at {old}, found {len(matches)} entries')
        matches[0][1:4] = new


def patches(index, borders):
    field = json.loads(index)
    ridge = json.loads(borders)
    seat(field['M472']['placements'], FIELD)
    seat(ridge['M472']['m'], RIDGE)
    return {
        'index.json': json.dumps(field, ensure_ascii=False, indent=2).encode(),
        'borders.json': json.dumps(ridge, separators=(',', ':')).encode(),
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    opts = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / '_tools/rpgcobo-tool/project/resource/native_environment'
    edits = patches((root/'index.json').read_bytes(), (root/'borders.json').read_bytes())
    for name, data in edits.items():
        path = root / name
        if data != path.read_bytes():
            if not opts.apply:
                raise SystemExit(f'{name} needs M472 tree placement')
            tmp = path.with_suffix('.canopy.tmp')
            with tmp.open('xb') as f:
                f.write(data)
            tmp.replace(path)
