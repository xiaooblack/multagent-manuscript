"""Rebuild a DOCX from marked English revisions without losing formulas or formatting.

Usage:
  python build_docx.py --workdir <dir> [--output <new.docx>] [--overwrite]
                       rev_final_T1.json rev_final_T2.json ...

Safety properties:
- Never modifies the source English DOCX (a new output file is always created).
- Checks that every edited paragraph still matches the extracted original text
  (optimistic concurrency guard against user edits made during the run).
- Rebuilds only paragraphs present in editable_items.json and provided revisions.
- Opaque objects (MathType, drawings, native math, fields, hyperlinks, notes)
  are restored as deep copies of the original XML elements in original order.
- Verifies the rebuilt paragraphs against an independent canonical event stream
  (every character's formatting and every placeholder), and refuses to write
  output on mismatch.
"""
import argparse
import json
import os
import zipfile
from lxml import etree

from docx_markup import (NS, W, serialize_paragraph, canonical_events,
                         replace_paragraph_content, localname)
from validate_revisions import check_item, merge_revision_files


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workdir', required=True)
    ap.add_argument('--output', help='Output DOCX path (default: <english>_Revised.docx beside the source)')
    ap.add_argument('--overwrite', action='store_true', help='Allow replacing an existing output file')
    ap.add_argument('--allow-unsafe', action='store_true', help='Also rebuild items flagged as unsafe (fields, tracked changes, comments) - NOT recommended')
    ap.add_argument('files', nargs='+', help='Revision JSON files')
    args = ap.parse_args()

    with open(os.path.join(args.workdir, 'editable_items.json'), encoding='utf-8') as f:
        items = json.load(f)
    with open(os.path.join(args.workdir, 'docx_info.json'), encoding='utf-8') as f:
        info = json.load(f)
    revisions = merge_revision_files(args.files)

    src_path = info['source_english']
    out_path = args.output or os.path.splitext(src_path)[0] + '_Revised.docx'
    if os.path.abspath(out_path) == os.path.abspath(src_path):
        raise SystemExit('Refusing to overwrite the source English DOCX. Choose a different --output path.')
    if os.path.exists(out_path) and not args.overwrite:
        raise SystemExit(f'Output already exists: {out_path}. Pass --overwrite to replace it.')

    with zipfile.ZipFile(src_path) as z:
        root = etree.fromstring(z.read('word/document.xml'))
    body = root.find('w:body', NS)
    children = list(body)

    changed = []
    skipped_unsafe = []
    for iid, item in sorted(items.items(), key=lambda kv: kv[1]['body_index']):
        if iid not in revisions:
            continue
        if not item.get('rebuild_safe', True) and not args.allow_unsafe:
            skipped_unsafe.append(iid)
            continue
        revised = revisions[iid].get('revised', '')
        errors = check_item(item, revised)
        if errors:
            raise SystemExit(f'Hard validation errors in {iid}: {errors}')
        p = children[item['body_index']]
        current_plain = serialize_paragraph(p)[2]
        if current_plain != item['en_plain']:
            raise SystemExit(f'Source paragraph {iid} changed since extraction. Re-run extract_docx.py on the current source file.')
        replace_paragraph_content(p, revised)
        changed.append(iid)

        # Verify the rebuilt paragraph semantically, character by character.
        actual_annotated, _, _, _ = serialize_paragraph(p)
        if canonical_events(revised) != canonical_events(actual_annotated):
            raise SystemExit(f'Format/content verification failed in {iid}')

    if not changed:
        raise SystemExit('No paragraphs changed. Check that revision IDs match editable_items.json.')

    # Confirm every non-target paragraph is byte-for-byte text-identical.
    for bi, p in enumerate(children):
        if localname(p) != 'p':
            continue
        iid = f'p{bi:03d}'
        if iid in changed or iid not in items:
            continue
        expected = items[iid]['en_plain']
        if serialize_paragraph(p)[2] != expected:
            raise SystemExit(f'Unexpected change in non-target paragraph {iid}')

    tmp_path = out_path + '.tmp'
    if os.path.exists(tmp_path):
        os.remove(tmp_path)
    with zipfile.ZipFile(src_path, 'r') as zin, zipfile.ZipFile(tmp_path, 'w', compression=zipfile.ZIP_DEFLATED) as zout:
        for info_entry in zin.infolist():
            data = zin.read(info_entry.filename)
            if info_entry.filename == 'word/document.xml':
                data = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone='yes')
            zout.writestr(info_entry, data)

    with zipfile.ZipFile(tmp_path) as z:
        assert z.testzip() is None, 'Output ZIP integrity check failed'
        out_root = etree.fromstring(z.read('word/document.xml'))
    with zipfile.ZipFile(src_path) as z:
        src_root = etree.fromstring(z.read('word/document.xml'))
    for tag in ('object', 'drawing'):
        n1 = len(src_root.xpath(f'//w:{tag}', namespaces=NS))
        n2 = len(out_root.xpath(f'//w:{tag}', namespaces=NS))
        if n1 != n2:
            raise SystemExit(f'w:{tag} count changed: {n1} -> {n2}')
    os.replace(tmp_path, out_path)

    print(f'Wrote {out_path}')
    print(f'Changed paragraphs ({len(changed)}):', ', '.join(changed))
    if skipped_unsafe:
        print('Skipped unsafe items (kept original):', skipped_unsafe)
    print('Verified: per-character formatting, placeholder order, non-target paragraphs unchanged, ZIP integrity.')


if __name__ == '__main__':
    main()
