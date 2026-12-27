"""Round-trip smoke test for the multagent-manuscript scripts.

Runs extract -> validate(unchanged originals) -> build(unchanged originals) and
asserts that all placeholder tokens and formatting survive, all objects remain,
and a NEW DOCX is produced without modifying the source.

Usage:
  python smoke_test.py --english <file.docx> [--chinese <file.docx>] [--pairs 11:1,12:2]
                       [--ranges 8,11-16] [--workdir <dir>]
"""
import argparse
import json
import os
import subprocess
import sys
import zipfile
from lxml import etree

from docx_markup import NS, serialize_paragraph, canonical_events


def run(cmd, label):
    print('\n===', label, '===')
    print(' '.join(cmd))
    result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    print(result.stdout)
    if result.returncode != 0:
        print(result.stderr)
        raise SystemExit(f'{label} failed with code {result.returncode}')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--english', required=True)
    ap.add_argument('--chinese')
    ap.add_argument('--pairs', default='')
    ap.add_argument('--ranges', default='')
    ap.add_argument('--workdir', required=True)
    ap.add_argument('--keep-output', action='store_true', help='Keep the smoke-test output DOCX for manual inspection')
    args = ap.parse_args()

    scripts_dir = os.path.dirname(os.path.abspath(__file__))
    py = sys.executable
    workdir = os.path.abspath(args.workdir)
    os.makedirs(workdir, exist_ok=True)

    extract_cmd = [py, os.path.join(scripts_dir, 'extract_docx.py'),
                   '--english', args.english, '--workdir', workdir]
    if args.chinese:
        extract_cmd += ['--chinese', args.chinese]
    if args.ranges:
        extract_cmd += ['--ranges', args.ranges]
    else:
        extract_cmd += ['--all-prose']
    if args.pairs:
        extract_cmd += ['--pairs', args.pairs]
    run(extract_cmd, 'extract_docx.py')

    with open(os.path.join(workdir, 'editable_items.json'), encoding='utf-8') as f:
        items = json.load(f)
    if not items:
        raise SystemExit('No editable items found. Adjust --ranges or check the source DOCX.')
    print(f'{len(items)} editable items selected:', ', '.join(items.keys()))

    # Validate that unchanged originals pass all hard checks.
    from validate_revisions import check_item
    failures = {iid: check_item(it, it['en_annotated']) for iid, it in items.items()}
    failures = {k: v for k, v in failures.items() if v}
    if failures:
        raise SystemExit(f'Original marked text failed validation: {failures}')
    print('check_item on unchanged originals: PASS')

    # Roundtrip canonical identity for all selected items.
    with zipfile.ZipFile(args.english) as z:
        root = etree.fromstring(z.read('word/document.xml'))
    body = root.find('w:body', NS)
    children = list(body)
    from docx_markup import replace_paragraph_content
    for iid, it in items.items():
        if not it.get('rebuild_safe', True):
            print('Skipped unsafe roundtrip item:', iid)
            continue
        p = children[it['body_index']]
        replace_paragraph_content(p, it['en_annotated'])
        annotated_after, _, _, _ = serialize_paragraph(p)
        if canonical_events(it['en_annotated']) != canonical_events(annotated_after):
            raise SystemExit(f'Roundtrip mismatch in {iid}')
    print('Roundtrip canonical event identity (all safe items): PASS')

    # Write unchanged revision file and build a NEW docx to validate full pipeline.
    rev_path = os.path.join(workdir, 'rev_smoke.json')
    with open(rev_path, 'w', encoding='utf-8') as f:
        json.dump([{'id': iid, 'revised': it['en_annotated'], 'notes': 'unchanged smoke test'}
                   for iid, it in items.items()], f, ensure_ascii=False, indent=2)
    run([py, os.path.join(scripts_dir, 'validate_revisions.py'),
         '--workdir', workdir, rev_path], 'validate_revisions.py')

    out_docx = os.path.join(workdir, 'smoke_output.docx')
    run([py, os.path.join(scripts_dir, 'build_docx.py'),
         '--workdir', workdir, '--output', out_docx, '--overwrite', rev_path], 'build_docx.py')

    with zipfile.ZipFile(args.english) as z:
        src_root = etree.fromstring(z.read('word/document.xml'))
    with zipfile.ZipFile(out_docx) as z:
        out_root = etree.fromstring(z.read('word/document.xml'))
    for tag in ('object', 'drawing'):
        a = len(src_root.xpath(f'//w:{tag}', namespaces=NS))
        b = len(out_root.xpath(f'//w:{tag}', namespaces=NS))
        assert a == b, f'{tag} count changed: {a} -> {b}'
    print('Object/drawing counts preserved: PASS')
    print('SMOKE TEST PASSED. Output (unchanged content, rebuilt runs):', out_docx)
    if not args.keep_output:
        print('Set --keep-output if you want to inspect it manually, or delete it after checking.')


if __name__ == '__main__':
    main()
