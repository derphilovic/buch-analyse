import json
import csv
from pathlib import Path

# Mapping (0-based columns):
# 0 id
# 1 ISBN
# 2 autor
# 3 titel
# 4 Untertitel
# 5 Band
# 6 Verlagsort
# 7 Verlag
# 8 Erscheinungsjahr
# 9 Verfasserwerk
#10 Nebeneinträge
#11 Medienart
#12 Systematikgruppe
#13 regal
#14 nummer
#15 Umfang
#16 Schlagwort
#17 Reihe
#18 Annotation
#19 Auflage
#20 Fußnote

CSV_PATH = Path('file.csv')
BACKUP_PATH = Path('file.csv.bak')
JSON_PRI = Path('data_updated.json')
JSON_FALLBACK = Path('data.json')


def load_books():
    p = JSON_PRI if JSON_PRI.exists() else JSON_FALLBACK
    if not p.exists():
        return {}
    with p.open('r', encoding='utf-8') as f:
        data = json.load(f)
    items = data.get('items', []) if isinstance(data, dict) else []
    by_id = {}
    for it in items:
        bid = it.get('id')
        if bid is None:
            # Try to find id inside volumeInfo or skip
            continue
        by_id[str(bid)] = it
    return by_id


def first_isbn(volume):
    if not isinstance(volume, dict):
        return ''
    ids = volume.get('industryIdentifiers') or []
    if isinstance(ids, list):
        for ident in ids:
            if isinstance(ident, dict):
                typ = (ident.get('type') or '').upper()
                val = ident.get('identifier')
                if val and 'ISBN' in typ:
                    return str(val)
            elif isinstance(ident, str) and ident.strip():
                return ident.strip()
    # alternative keys
    for key in ('ISBN_13','ISBN_10','isbn','isbn13','isbn10'):
        v = volume.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip()
        if isinstance(v, list) and v:
            for x in v:
                if isinstance(x, str) and x.strip():
                    return x.strip()
    return ''


def year_from_date(date_str):
    if not date_str:
        return ''
    s = str(date_str)
    # look for 4-digit year at start
    if len(s) >= 4 and s[:4].isdigit():
        return s[:4]
    # fallback: find any 4-digit number
    import re
    m = re.search(r"(\d{4})", s)
    return m.group(1) if m else ''


def safe_str(val):
    if val is None:
        return ''
    if isinstance(val, (list, tuple)):
        return ', '.join(str(x) for x in val if x is not None)
    return str(val)


def main():
    books_by_id = load_books()
    if not CSV_PATH.exists():
        print('file.csv not found')
        return

    # Backup
    BACKUP_PATH.write_bytes(CSV_PATH.read_bytes())
    print(f'Backup written to {BACKUP_PATH}')

    out_lines = []
    changed_samples = []

    with CSV_PATH.open(encoding='utf-8') as f:
        for line in f:
            line = line.rstrip('\n')
            cols = line.split(';')
            # Ensure exactly 21 columns (pad with empty strings or trim)
            if len(cols) < 21:
                cols += [''] * (21 - len(cols))
            elif len(cols) > 21:
                # keep extras appended to last column to preserve data
                cols = cols[:20] + [';'.join(cols[20:])]

            id_col = cols[0].strip()
            book = books_by_id.get(id_col)
            if not book:
                out_lines.append(';'.join(cols))
                continue

            vol = book.get('volumeInfo', {})

            # Fill mapping
            cols[0] = id_col or str(book.get('id',''))
            isbn = first_isbn(vol)
            if isbn:
                cols[1] = isbn
            # author: prefer first author
            authors = vol.get('authors') or []
            cols[2] = safe_str(authors[0] if authors else cols[2])
            cols[3] = safe_str(vol.get('title') or cols[3])
            cols[4] = safe_str(vol.get('subtitle') or cols[4])
            cols[5] = safe_str(vol.get('volume') or cols[5])
            cols[6] = safe_str(vol.get('publishingLocation') or cols[6])
            cols[7] = safe_str(vol.get('publisher') or cols[7])
            cols[8] = safe_str(year_from_date(vol.get('publishedDate') or cols[8]))
            # preserve existing for unknown fields
            cols[9] = cols[9]
            cols[10] = cols[10]
            cols[11] = safe_str(vol.get('mediaType') or cols[11])
            # systematikgroup from first category
            cats = vol.get('categories') or []
            cols[12] = safe_str(cats[0] if cats else cols[12])
            cols[13] = safe_str(vol.get('shelf') or cols[13])
            cols[14] = safe_str(vol.get('shelfNumber') or cols[14])
            cols[15] = safe_str(vol.get('pageCount') or cols[15])
            # Schlagwort from keywords list
            cols[16] = safe_str(vol.get('keywords') or cols[16])
            cols[17] = safe_str(vol.get('series') or cols[17])
            # Annotation: prefer notes then description
            cols[18] = safe_str(vol.get('notes') or vol.get('description') or cols[18])
            cols[19] = safe_str(vol.get('edition') or cols[19])
            cols[20] = cols[20]

            new_line = ';'.join(cols)
            out_lines.append(new_line)

            # capture sample of changed rows
            changed_samples.append(new_line)
            if len(changed_samples) >= 10:
                # keep first 10
                pass

    # Write updated CSV
    with CSV_PATH.open('w', encoding='utf-8') as f:
        for ln in out_lines:
            f.write(ln + '\n')

    print('file.csv updated')
    print('\nSample updated lines:')
    for ln in changed_samples[:20]:
        print(ln)

if __name__ == '__main__':
    main()
