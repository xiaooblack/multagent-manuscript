"""Shared DOCX markup utilities for the multagent-manuscript skill.

Design goals:
- Agents edit MARKED STRINGS, never the DOCX file directly.
- Opaque inline objects (MathType OLE, drawings, native OMML math, field codes,
  footnotes, hyperlinks) are replaced by [[TYPEn]] placeholders and restored as
  exact deep copies of the original XML elements when rebuilding.
- Ordinary text formatting is serialized with <i>, <sup>, <sub> and <sym> tags.
- Rebuilding must preserve every character's formatting and every placeholder
  in its original order. Use canonical_events() to verify that invariant.
"""
import re
import copy
from lxml import etree

NS = {
    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'm': 'http://schemas.openxmlformats.org/officeDocument/2006/math',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
}
W = '{%s}' % NS['w']
XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'

RPR_ORDER = [
    'rStyle', 'rFonts', 'b', 'bCs', 'i', 'iCs', 'caps', 'smallCaps', 'strike', 'dstrike',
    'outline', 'shadow', 'emboss', 'imprint', 'noProof', 'snapToGrid', 'vanish', 'webHidden',
    'color', 'spacing', 'w', 'kern', 'position', 'sz', 'szCs', 'highlight', 'u', 'effect',
    'bdr', 'shd', 'fitText', 'vertAlign', 'rtl', 'cs', 'em', 'lang', 'eastAsianLayout',
    'specVanish', 'oMath',
]
RPR_RANK = {name: i for i, name in enumerate(RPR_ORDER)}

TOKEN_RE = re.compile(r'\[\[(EQ|FIG|FIELD|LINK|NOTE)(\d+)\]\]')
TAG_OR_TOKEN_RE = re.compile(r'<(/?)(i|sup|sub|sym)>|(\[\[(?:EQ|FIG|FIELD|LINK|NOTE)\d+\]\])')

SKIP_PPR_CHILDREN = {'pPr', 'proofErr', 'bookmarkStart', 'bookmarkEnd'}
UNSAFE_BLOCK_CHILDREN = {'ins', 'del', 'moveFrom', 'moveTo', 'sdt', 'customXml', 'txbxContent'}
UNICODE_SUPSUB = set('⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺₀₁₂₃₄₅₆₇₈₉₋₊ᵢᵣ')


def localname(el):
    return etree.QName(el).localname


def run_flags(r):
    """(superscript, subscript, italic, cambria_math) flags of a text run."""
    rpr = r.find('w:rPr', NS)
    sup = sub = False
    if rpr is not None:
        va = rpr.find('w:vertAlign', NS)
        if va is not None:
            v = va.get(W + 'val')
            sup = v == 'superscript'
            sub = v == 'subscript'
    it = False
    sym = False
    if rpr is not None:
        ie = rpr.find('w:i', NS)
        it = ie is not None and ie.get(W + 'val') not in ('0', 'false')
        rf = rpr.find('w:rFonts', NS)
        sym = rf is not None and rf.get(W + 'ascii') == 'Cambria Math'
    return (sup, sub, it, sym)


def opaque_kind(child):
    """Return the placeholder prefix for an opaque XML child, or None for plain text runs."""
    ln = localname(child)
    if ln == 'hyperlink':
        return 'LINK'
    if ln != 'r':
        return None
    if child.find('w:object', NS) is not None or child.find('m:oMath', NS) is not None:
        return 'EQ'
    if child.find('w:drawing', NS) is not None or child.find('w:pict', NS) is not None:
        return 'FIG'
    if child.find('w:fldChar', NS) is not None or child.find('w:instrText', NS) is not None or child.find('w:fldSimple', NS) is not None:
        return 'FIELD'
    if child.find('w:footnoteReference', NS) is not None or child.find('w:endnoteReference', NS) is not None:
        return 'NOTE'
    return None


def paragraph_risks(p):
    risks = []
    for child in p:
        ln = localname(child)
        if ln in UNSAFE_BLOCK_CHILDREN:
            risks.append(f'unsupported block element <{ln}>')
        if ln in ('commentRangeStart', 'commentRangeEnd', 'commentReference'):
            risks.append(f'comment anchor <{ln}>')
    return risks


def serialize_paragraph(p):
    """Serialize a w:p into a marked string plus token metadata.

    Returns (annotated_text, tokens, plain_text, risks).
    tokens maps e.g. '[[EQ1]]' -> {'kind': 'r'|'hyperlink', 'ordinal': n}
    where ordinal counts opaque children of that same kind (1-based).
    """
    out = []
    tokens = {}
    plain_parts = []
    counters = {}
    for child in p:
        ln = localname(child)
        if ln in SKIP_PPR_CHILDREN:
            continue
        kind = opaque_kind(child)
        if kind:
            counters[kind] = counters.get(kind, 0) + 1
            tok = f'[[{kind}{counters[kind]}]]'
            out.append(tok)
            tokens[tok] = {'kind': ln, 'ordinal': counters[kind]}
            continue
        if ln != 'r':
            # Unknown block element: keep its text but flag as risky
            for t in child.xpath('.//w:t', namespaces=NS):
                if t.text:
                    out.append(t.text)
                    plain_parts.append(t.text)
            continue
        flags = run_flags(child)
        for rc in child:
            rln = localname(rc)
            if rln == 't' and rc.text:
                text = rc.text
                sup, sub, it, sym = flags
                if sym:
                    text = '<sym>' + text + '</sym>'
                if it:
                    text = '<i>' + text + '</i>'
                if sup:
                    text = '<sup>' + text + '</sup>'
                elif sub:
                    text = '<sub>' + text + '</sub>'
                out.append(text)
                plain_parts.append(rc.text)
            elif rln == 'tab':
                out.append('\t')
                plain_parts.append('\t')
            elif rln == 'br':
                out.append(' ')
                plain_parts.append(' ')
    return ''.join(out), tokens, ''.join(plain_parts), paragraph_risks(p)


def token_to_element(p, token):
    """Map a placeholder back to the original direct child element of p."""
    m = TOKEN_RE.fullmatch(token)
    if not m:
        raise ValueError(f'Not a placeholder: {token}')
    prefix = m.group(1)
    ordinal = int(m.group(2))
    n = 0
    for child in p:
        if localname(child) in SKIP_PPR_CHILDREN:
            continue
        if opaque_kind(child) == prefix:
            n += 1
            if n == ordinal:
                return child
    raise KeyError(f'{token} not found in original paragraph')


def make_rpr(base_rpr, flags):
    """Create a fresh w:rPr in schema order, toggling italic/vertAlign/Cambria Math."""
    sup, sub, it, sym = flags
    elements = {}
    if base_rpr is not None:
        for ch in base_rpr:
            elements[localname(ch)] = copy.deepcopy(ch)
    if sym:
        rf = elements.get('rFonts')
        if rf is None:
            rf = etree.Element(W + 'rFonts')
        for attr in ('ascii', 'hAnsi', 'cs', 'eastAsia'):
            rf.set(W + attr, 'Cambria Math')
        elements['rFonts'] = rf
    if it:
        if elements.get('i') is None:
            elements['i'] = etree.Element(W + 'i')
        if elements.get('iCs') is None:
            elements['iCs'] = etree.Element(W + 'iCs')
    if sup or sub:
        va = etree.Element(W + 'vertAlign')
        va.set(W + 'val', 'superscript' if sup else 'subscript')
        elements['vertAlign'] = va
    rpr = etree.Element(W + 'rPr')
    for name, el in sorted(elements.items(), key=lambda kv: RPR_RANK.get(kv[0], 999)):
        rpr.append(el)
    return rpr


def clean_base_rpr(p):
    """Pick the most representative plain-text rPr from a paragraph and strip toggles."""
    groups = {}
    for r in p.findall('w:r', NS):
        if opaque_kind(r):
            continue
        sup, sub, it, sym = run_flags(r)
        if sup or sub or it or sym:
            continue
        rpr = r.find('w:rPr', NS)
        key = etree.tostring(rpr) if rpr is not None else b''
        n = len(''.join(r.xpath('./w:t/text()', namespaces=NS)))
        groups.setdefault(key, [rpr, 0])
        groups[key][1] += n
    if not groups:
        return None
    _, (rpr, _) = max(groups.items(), key=lambda kv: kv[1][1])
    base = copy.deepcopy(rpr) if rpr is not None else None
    if base is None:
        return None
    for ch in list(base):
        if localname(ch) in ('i', 'iCs', 'b', 'bCs', 'vertAlign', 'position'):
            base.remove(ch)
    return base


def parse_marked(text):
    """Parse a marked string into events, validating tag nesting.

    Returns (events, errors). Each event is ('text', flags, text) or ('token', token_name).
    """
    events = []
    errors = []
    stack = []
    buf = []

    def flush():
        if not buf:
            return
        s = ''.join(buf)
        buf.clear()
        if not s:
            return
        flags = ('sup' in stack, 'sub' in stack, 'i' in stack, 'sym' in stack)
        if events and events[-1][0] == 'text' and events[-1][1] == flags:
            events[-1] = ('text', flags, events[-1][2] + s)
        else:
            events.append(('text', flags, s))

    pos = 0
    for m in TAG_OR_TOKEN_RE.finditer(text):
        buf.append(text[pos:m.start()])
        pos = m.end()
        if m.group(3):
            flush()
            events.append(('token', m.group(3)))
        elif m.group(1) == '':
            # CRITICAL: flush BEFORE pushing the opening tag so preceding text
            # keeps its old formatting.
            flush()
            stack.append(m.group(2))
        else:
            # CRITICAL: flush BEFORE popping so inner text keeps tag formatting.
            flush()
            if not stack or stack[-1] != m.group(2):
                errors.append(f'mismatched closing tag {m.group(0)} (stack={stack})')
            else:
                stack.pop()
    buf.append(text[pos:])
    flush()
    if stack:
        errors.append(f'unclosed tags {stack}')
    return events, errors


def canonical_events(text):
    """Expand a marked string into a canonical, directly comparable event stream."""
    events, errors = parse_marked(text)
    if errors:
        raise ValueError('; '.join(errors))
    out = []
    for ev in events:
        if ev[0] == 'token':
            out.append(('token', ev[1]))
        else:
            flags = ev[1]
            for ch in ev[2]:
                out.append(('char', flags, ch))
    return out


def build_children(p, marked_text, base_rpr):
    """Build replacement children (w:r and opaque elements) for a paragraph.

    p must be the ORIGINAL paragraph element, used to resolve placeholder elements.
    Returns list of new XML children (excluding w:pPr).
    """
    events, errors = parse_marked(marked_text)
    if errors:
        raise ValueError('; '.join(errors))
    children = []
    for ev in events:
        if ev[0] == 'token':
            children.append(copy.deepcopy(token_to_element(p, ev[1])))
            continue
        flags = ev[1]
        text = ev[2]
        if not text:
            continue
        r = etree.Element(W + 'r')
        rpr = make_rpr(base_rpr, flags)
        if len(rpr):
            r.append(rpr)
        t = etree.SubElement(r, W + 't')
        t.set(XML_SPACE, 'preserve')
        t.text = text
        children.append(r)
    return children


def replace_paragraph_content(p, marked_text):
    """Replace a paragraph's content while keeping pPr and non-run structural markers.

    Returns a set of original text of the paragraph for verification purposes.
    This function deep-copies opaque elements from p itself, so p must still
    contain the ORIGINAL content when called.
    """
    base = clean_base_rpr(p)
    new_children = build_children(p, marked_text, base)
    keep = []
    for child in list(p):
        ln = localname(child)
        if ln in ('pPr', 'bookmarkStart', 'bookmarkEnd'):
            keep.append(child)
        p.remove(child)
    for child in keep:
        p.append(child)
    for child in new_children:
        p.append(child)


def tokens_in(text):
    return TOKEN_RE.findall(text)


def strip_marked(text):
    """Plain text without tags/placeholders (placeholders removed)."""
    events, _ = parse_marked(text)
    return ''.join(ev[2] for ev in events if ev[0] == 'text')


def omml_children(el):
    if el is None:
        return ''
    return ''.join(omml_text(c) for c in el)


def omml_text(el):
    if el is None:
        return ''
    tag = localname(el)
    if tag == 't':
        return el.text or ''
    if tag == 'f':
        return '(' + omml_children(el.find('m:num', NS)) + ')/(' + omml_children(el.find('m:den', NS)) + ')'
    if tag == 'sSup':
        return omml_children(el.find('m:e', NS)) + '^(' + omml_children(el.find('m:sup', NS)) + ')'
    if tag == 'sSub':
        return omml_children(el.find('m:e', NS)) + '_(' + omml_children(el.find('m:sub', NS)) + ')'
    if tag == 'sSubSup':
        return omml_children(el.find('m:e', NS)) + '_(' + omml_children(el.find('m:sub', NS)) + ')^(' + omml_children(el.find('m:sup', NS)) + ')'
    if tag == 'rad':
        return 'sqrt(' + omml_children(el.find('m:e', NS)) + ')'
    if tag == 'd':
        return '(' + omml_children(el.find('m:e', NS)) + ')'
    if tag == 'nary':
        ch = (el.xpath('./m:naryPr/m:chr/@m:val', namespaces=NS) or ['sum'])[0]
        return ch + '[' + omml_children(el.find('m:sub', NS)) + ']^[' + omml_children(el.find('m:sup', NS)) + '](' + omml_children(el.find('m:e', NS)) + ')'
    return omml_children(el)


SUPMAP = dict(zip('⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺', '0123456789-+'))
SUBMAP = dict(zip('₀₁₂₃₄₅₆₇₈₉₋₊', '0123456789-+'))


def unicode_ss_to_tags(text):
    res = []
    i = 0
    while i < len(text):
        if text[i] in SUPMAP:
            j = i
            while j < len(text) and text[j] in SUPMAP:
                j += 1
            res.append('<sup>' + ''.join(SUPMAP[c] for c in text[i:j]) + '</sup>')
            i = j
        elif text[i] in SUBMAP:
            j = i
            while j < len(text) and text[j] in SUBMAP:
                j += 1
            res.append('<sub>' + ''.join(SUBMAP[c] for c in text[i:j]) + '</sub>')
            i = j
        else:
            res.append(text[i])
            i += 1
    return ''.join(res)


def serialize_chinese_paragraph(p):
    """Serialize Chinese source text, linearizing native OMML and unicode super/subscripts."""
    out = []

    def walk(el):
        for c in el:
            ln = localname(c)
            nsuri = etree.QName(c).namespace
            if nsuri == NS['m'] and ln in ('oMath', 'oMathPara'):
                out.append('[[MATH: ' + omml_children(c) + ']]')
                continue
            if nsuri == NS['w'] and ln == 't' and c.text:
                out.append(unicode_ss_to_tags(c.text))
                continue
            if ln in ('pPr', 'rPr'):
                continue
            walk(c)

    walk(p)
    return ''.join(out)
