#!/usr/bin/env python3
"""Compare a previous course archive and its notes with a separate fresh extraction.

Reports changed material for review. Does not make requests or modify either archive.
"""
import argparse
import hashlib
import json
from pathlib import Path

from audit_course import check_passages, public_headings
from course_config import inventory_entries, url_key
from validate_notes import load_object


def identity(source):
    return (url_key(source['source_url']), url_key(source.get('canonical_url') or source['source_url']),
            source['source_label'])


def edition(root):
    inventory = load_object(root / 'inventory.json')
    course = inventory.get('course_id', 'civilization')
    sources, owners = [], {}
    for entry in inventory_entries(inventory):
        directory = root / entry['directory']
        source = load_object(directory / 'source.json')
        number = entry['lecture_number']
        if (source.get('course_id', 'civilization') != course
                or entry.get('course_id', course) != course
                or source['lecture_number'] != number
                or source['source_label'] != entry['source_label']
                or url_key(source['source_url']) != url_key(entry['url'])):
            raise ValueError(f'{directory}: source does not match inventory')
        for key in identity(source)[:2]:
            if owners.setdefault(key, number) != number:
                raise ValueError(f'{directory}: ambiguous source URL {key}')
        for kind in ('text', 'html'):
            if kind == 'text':
                # The extractor appends a newline when writing article.txt.
                data = (directory / 'article.txt').read_bytes().removesuffix(b'\n')
            else:
                data = (directory / 'article.html').read_bytes()
            if hashlib.sha256(data).hexdigest() != source['hashes'][f'article_{kind}_sha256']:
                raise ValueError(f'{directory}: article {kind} differs from extraction')
        sources.append((directory, source))
    return (course, url_key(inventory['index_url'])), sources


def figure_hashes(source):
    return {f['url']: (f.get('archive') or {}).get('sha256') for f in source['figures']}


def compare(previous, current):
    course, old = edition(previous)
    other, new = edition(current)
    if course != other or len(old) > len(new):
        raise ValueError('Different course, index, or missing lectures. Reconcile inventories first.')
    headings = public_headings(source for _, source in new)
    rows = []
    for (directory, before), (_, after) in zip(old, new):
        if identity(before) != identity(after):
            raise ValueError(f'{directory}: source URL, canonical identity or label changed')
        notes = load_object(directory / 'notes.json')
        if (notes.get('course_id', 'civilization') != course[0]
                or notes['lecture_number'] != before['lecture_number']
                or url_key(notes['source_url']) != url_key(before['source_url'])
                or notes['source_sha256'] != before['hashes']['article_text_sha256']):
            raise ValueError(f'{directory}: notes do not match the previous source')
        count, missing = check_passages(notes['content'], headings)
        a, b = figure_hashes(before), figure_hashes(after)
        shared = a.keys() & b.keys()
        rows.append({
            'lecture': before['lecture_number'], 'url': before['source_url'],
            'text_changed': before['hashes']['article_text_sha256'] != after['hashes']['article_text_sha256'],
            'html_changed': before['hashes']['article_html_sha256'] != after['hashes']['article_html_sha256'],
            'previous_tables': len(before['tables']), 'current_tables': len(after['tables']),
            'removed_images': sorted(a.keys() - b.keys()), 'added_images': sorted(b.keys() - a.keys()),
            'changed_images': sorted(u for u in shared if a[u] and b[u] and a[u] != b[u]),
            'uncompared_images': sorted(u for u in shared if not a[u] or not b[u]),
            'passages': count, 'missing_passages': missing,
        })
    totals = {k: sum(row[k] for row in rows)
              for k in ('text_changed', 'html_changed', 'previous_tables', 'current_tables', 'passages')}
    for key in ('removed_images', 'added_images', 'changed_images', 'uncompared_images', 'missing_passages'):
        totals[key] = sum(len(row[key]) for row in rows)
    return {'course_id': course[0], 'compared': len(rows), 'counts': totals,
            'appended': [s['source_url'] for _, s in new[len(old):]], 'lectures': rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('previous', type=Path)
    parser.add_argument('current', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(compare(args.previous, args.current), ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, str(exc) + '\n')


if __name__ == '__main__':
    main()
