"""Validate agent-produced marked English revisions.

Can be imported by agents (check_item) or run as a CLI merge/validation tool.

Usage:
  python validate_revisions.py --workdir <dir> rev_init_T1.json rev_init_T2.json ...
"""
import argparse
import json
import os
import re
from collections import Counter

from docx_markup import TOKEN_RE, UNICODE_SUPSUB, parse_marked, strip_marked


def placeholder_sequence(text):
    return TOKEN_RE.findall(text)


def check_item(item, revised):
    """Return a list of hard errors for one revised marked string."""
    errors = []
    if not isinstance(revised, str) or not revised.strip():
        return ['empty or non-string revised text']
    _, parse_errors = parse_marked(revised)
    errors.extend(parse_errors)
    orig_seq = placeholder_sequence(item['en_annotated'])
    new_seq = placeholder_sequence(revised)
    if orig_seq != new_seq:
        errors.append(f'placeholder multiset/order mismatch: expected {orig_seq}, got {new_seq}')
    plain = strip_marked(revised)
    bad_ss = sorted(set(ch for ch in plain if ch in UNICODE_SUPSUB))
    if bad_ss:
        errors.append(f'Unicode super/subscript characters present: {bad_ss}')
    if re.search(r'\[\[MATH:', revised):
        errors.append('Chinese OMML marker [[MATH:]] leaked into English text')
    if '\t' in plain and '\t' not in item['en_plain']:
        errors.append('tab character introduced that was not present originally')
    return errors


def sentence_lengths(plain):
    # Advisory diagnostics only. These counts are never used as hard pass/fail
    # criteria; they only help spot staccato fragments or run-on sentence chains.
    t = re.sub(r'\b(Fig|Figs|et al|e\.g|i\.e)\.', r'\1<DOT>', plain)
    t = re.sub(r'(\d)\.(\d)', r'\1<DEC>\2', t)
    sentences = [s for s in re.split(r'(?<=[.!?])\s+', t) if s.strip()]
    return [len(re.findall(r'[A-Za-z0-9]+', s)) for s in sentences]


def style_warnings(item, revised):
    plain = strip_marked(revised)
    warnings = []
    for m in re.finditer(';', plain):
        s = m.start()
        l = plain.rfind('(', 0, s)
        r = plain.find(')', s)
        seg = plain[l:r + 1] if l >= 0 and r >= 0 else ''
        if not (l >= 0 and r >= 0 and re.search(r'\b(?:19|20)\d{2}\b', seg)):
            warnings.append(f'non-citation semicolon near: {plain[max(0, s - 30):s + 30]}')
    colons = [plain[max(0, m.start() - 25):m.start() + 25] for m in re.finditer(':', plain)
              if not plain[m.start():m.start() + 6] in ('http:', 'https:')]
    if colons:
        warnings.append(f'colons ({len(colons)}): {colons[:3]}')
    dashes = len(re.findall('[—–]', plain))
    if dashes:
        warnings.append(f'em/en dashes present: {dashes}')
    orig_plain = item.get('en_plain', '')
    n1 = Counter(re.findall(r'\d+(?:\.\d+)?', orig_plain))
    n2 = Counter(re.findall(r'\d+(?:\.\d+)?', plain))
    removed = list((n1 - n2).elements())
    added = list((n2 - n1).elements())
    if removed or added:
        warnings.append(f'number token changes removed={removed} added={added} (verify intentional)')
    return warnings


def merge_revision_files(paths):
    merged = {}
    for path in paths:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, dict):
            if 'revised' in data:
                data = [data]
            elif 'items' in data:
                data = data['items']
            elif all(isinstance(v, str) for v in data.values()):
                data = [{'id': k, 'revised': v} for k, v in data.items()]
            else:
                raise ValueError(f'Unsupported revision JSON shape in {path}')
        for obj in data:
            merged[obj['id']] = obj
    return merged


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workdir', required=True, help='Directory containing editable_items.json')
    ap.add_argument('files', nargs='+', help='Revision JSON files (lists or id->revised maps)')
    args = ap.parse_args()

    with open(os.path.join(args.workdir, 'editable_items.json'), encoding='utf-8') as f:
        items = json.load(f)
    merged = merge_revision_files(args.files)

    missing = sorted(set(items) - set(merged))
    extra = sorted(set(merged) - set(items))
    hard = {}
    warn = {}
    orig_sentences, new_sentences = [], []
    for iid, item in items.items():
        if iid not in merged:
            continue
        errors = check_item(item, merged[iid].get('revised', ''))
        if errors:
            hard[iid] = errors
        w = style_warnings(item, merged[iid].get('revised', ''))
        if w:
            warn[iid] = w
        orig_sentences += sentence_lengths(item['en_plain'])
        new_sentences += sentence_lengths(strip_marked(merged[iid].get('revised', '')))

    print('Missing IDs:', missing)
    print('Extra IDs:', extra)
    print('Hard errors:', len(hard))
    for iid, errs in hard.items():
        print(' ERR', iid, errs)
    for iid, ws in warn.items():
        for w in ws:
            print(' WARN', iid, w)
    if orig_sentences:
        print(f'Sentences: original n={len(orig_sentences)} mean={sum(orig_sentences) / len(orig_sentences):.1f} '
              f'vs revised n={len(new_sentences)} mean={sum(new_sentences) / len(new_sentences):.1f}')
        print(f'Short (<=12w) original={sum(1 for x in orig_sentences if x <= 12)} revised={sum(1 for x in new_sentences if x <= 12)}; '
              f'long (>=50w) original={sum(1 for x in orig_sentences if x >= 50)} revised={sum(1 for x in new_sentences if x >= 50)}')
    ok = not hard and not missing and not extra
    print('HARD_PASS =', ok)
    raise SystemExit(0 if ok else 1)


if __name__ == '__main__':
    main()
