"""Extract marked paragraphs and context files from DOCX files.

Usage:
  python extract_docx.py --english <english.docx> --workdir <dir> [--chinese <chinese.docx>]
                         [--ranges 8,11-16,19,25] [--all-prose]
                         [--pairs 11:1,12:2,13:3]

Outputs in --workdir:
  editable_items.json : marked text + placeholder metadata for each editable paragraph
  docx_info.json      : source hashes, whole-document structure and risk scan
  en_full_original.txt: all English body paragraphs with [P###] indices
  zh_full.txt         : Chinese paragraphs with [Z###] indices (if --chinese given)

This script NEVER modifies the source DOCX files.
"""
import argparse
import hashlib
import json
import os
import re
import zipfile
from lxml import etree

from docx_markup import (NS, W, serialize_paragraph, serialize_chinese_paragraph, localname)

SKIP_STYLES = {'EndNoteBibliography', 'ArticleTitle', 'Authors', 'Affiliations', 'MTDisplayEquation',
               'H1', 'Instructions', 'ComponentName'}
SKIP_LABELS = {'ABSTRACT', 'REFERENCES'}


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def expand_ranges(spec):
    """Expand '8,11-16,19' into a set of integer indices."""
    out = set()
    if not spec:
        return out
    for part in spec.split(','):
        part = part.strip()
        if not part:
            continue
        if '-' in part:
            a, b = part.split('-', 1)
            out.update(range(int(a), int(b) + 1))
        else:
            out.add(int(part))
    return out


def expand_pairs(spec):
    """Expand '11:1,12:2' into {11: 1, 12: 2}."""
    out = {}
    if not spec:
        return out
    for part in spec.split(','):
        part = part.strip()
        if part:
            a, b = part.split(':', 1)
            out[int(a)] = int(b)
    return out


def document_scan(root):
    checks = {
        'w:object': '//w:object',
        'w:drawing': '//w:drawing',
        'm:oMath': '//m:oMath',
        'w:fldChar': '//w:fldChar',
        'w:instrText': '//w:instrText',
        'w:hyperlink': '//w:hyperlink',
        'w:footnoteReference': '//w:footnoteReference',
        'w:endnoteReference': '//w:endnoteReference',
        'w:ins': '//w:ins',
        'w:del': '//w:del',
        'w:commentRangeStart': '//w:commentRangeStart',
        'w:commentReference': '//w:commentReference',
        'w:txbxContent': '//w:txbxContent',
        'w:vanish': '//w:vanish',
    }
    return {name: len(root.xpath(expr, namespaces=NS)) for name, expr in checks.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--english', required=True, help='English DOCX to polish/revise')
    ap.add_argument('--chinese', help='Optional Chinese source DOCX')
    ap.add_argument('--workdir', required=True)
    ap.add_argument('--ranges', default='', help='Body-child indices to edit, e.g. 8,11-16,19')
    ap.add_argument('--all-prose', action='store_true', help='Select all safe prose paragraphs (skips figures, equations, bibliography, unsafe paragraphs)')
    ap.add_argument('--pairs', default='', help='English body index to Chinese body index mapping, e.g. 11:1,12:2')
    args = ap.parse_args()

    os.makedirs(args.workdir, exist_ok=True)
    with zipfile.ZipFile(args.english) as z:
        en_root = etree.fromstring(z.read('word/document.xml'))
    en_body = en_root.find('w:body', NS)
    en_children = list(en_body)

    info = {
        'source_english': os.path.abspath(args.english),
        'source_english_sha256': sha256(args.english),
        'source_chinese': os.path.abspath(args.chinese) if args.chinese else None,
        'source_chinese_sha256': sha256(args.chinese) if args.chinese else None,
        'document_scan': document_scan(en_root),
        'ranges_requested': args.ranges,
        'all_prose': bool(args.all_prose),
    }

    scan = info['document_scan']
    if scan['w:ins'] or scan['w:del']:
        info['warnings'] = ['Tracked changes (w:ins/w:del) detected. Accept or reject revisions before rebuilding affected paragraphs.']
    if scan['w:commentReference'] or scan['w:commentRangeStart']:
        info.setdefault('warnings', []).append('Comments detected. Comment anchors inside edited paragraphs are not rebuilt; exclude them from --ranges.')

    chosen = expand_ranges(args.ranges)
    pairs = expand_pairs(args.pairs)
    items = {}
    full_en = []
    risky_selected = []

    for bi, child in enumerate(en_children):
        ln = localname(child)
        if ln != 'p':
            full_en.append(f'[P{bi:03d}] [TABLE]' if ln == 'tbl' else f'[P{bi:03d}] [{ln}]')
            continue
        annotated, tokens, plain, risks = serialize_paragraph(child)
        full_en.append(f'[P{bi:03d}] {plain}')
        pstyle = child.find('w:pPr/w:pStyle', NS)
        style = pstyle.get(W + 'val') if pstyle is not None else ''
        is_figure_para = bool(child.xpath('./w:r[w:drawing]', namespaces=NS))
        select = False
        if bi in chosen:
            select = True
        elif args.all_prose:
            select = (bool(plain.strip()) and plain.strip().upper() not in SKIP_LABELS
                      and not is_figure_para and style not in SKIP_STYLES and not tokens.get('[[FIELD1]]'))
        if select:
            iid = f'p{bi:03d}'
            unsafe = risks or ('[[FIELD1]]' in tokens)
            if unsafe:
                risky_selected.append(iid)
            items[iid] = {
                'id': iid,
                'body_index': bi,
                'style': style,
                'en_annotated': annotated,
                'en_plain': plain,
                'zh_source': '',
                'tokens': tokens,
                'risks': risks + (['contains field codes'] if '[[FIELD1]]' in tokens else []),
                'rebuild_safe': not unsafe,
            }

    if risky_selected:
        info.setdefault('warnings', []).append('These selected items need manual review before rebuilding: ' + ', '.join(risky_selected))

    if args.chinese:
        with zipfile.ZipFile(args.chinese) as z:
            zh_root = etree.fromstring(z.read('word/document.xml'))
        zh_body = zh_root.find('w:body', NS)
        zh_lines = []
        for zi, child in enumerate(zh_body):
            ln = localname(child)
            if ln == 'p':
                zh_lines.append(f'[Z{zi:03d}] {serialize_chinese_paragraph(child)}')
            elif ln == 'tbl':
                zh_lines.append(f'[Z{zi:03d}] [TABLE]')
        with open(os.path.join(args.workdir, 'zh_full.txt'), 'w', encoding='utf-8') as f:
            f.write('\n\n'.join(zh_lines))
        for en_idx, zh_idx in pairs.items():
            iid = f'p{en_idx:03d}'
            if iid in items:
                zprefix = f'[Z{zh_idx:03d}] '
                match = next((line for line in zh_lines if line.startswith(zprefix)), '')
                items[iid]['zh_source'] = match

    with open(os.path.join(args.workdir, 'editable_items.json'), 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    with open(os.path.join(args.workdir, 'docx_info.json'), 'w', encoding='utf-8') as f:
        json.dump(info, f, ensure_ascii=False, indent=2)
    with open(os.path.join(args.workdir, 'en_full_original.txt'), 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(full_en))

    print(f'Extracted {len(items)} editable items to {args.workdir}')
    print('Document scan:', scan)
    if info.get('warnings'):
        for w in info['warnings']:
            print('WARNING:', w)
    unsafe = [iid for iid, it in items.items() if not it['rebuild_safe']]
    if unsafe:
        print('Items requiring manual review (not safe to auto-rebuild):', unsafe)


if __name__ == '__main__':
    main()
