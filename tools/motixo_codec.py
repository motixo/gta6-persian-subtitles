#!/usr/bin/env python3
"""Bidirectional Scaleform codec for Persian subtitles.tsv packs.

Pure Python 3 standard library (zero external dependencies).
Decodes visual-LTR Arabic Presentation Form text into editable logical UTF-8
while preserving game tags (~sl:...~, ~INPUT_...~, ~BLIP_...~, ~n~, ~b~, ~o~,
~s~, ~1~, etc.), @mentions, #hashtags, Persian/ASCII digits, and ZWNJs.
Encodes edited logical UTF-8 back to visual-LTR subtitles.tsv format, and can
optionally repack a drop-in persian_subtitles.zip preserving persian_font.gfx.
"""
from __future__ import annotations

import argparse
import io
import pathlib
import re
import sys
import time
import unicodedata
import zipfile

# Presentation-form table matching the 131 Scaleform glyphs in persian_font.gfx.
# Tuple order: (ISOLATED, FINAL, INITIAL, MEDIAL).
SHAPES: dict[str, tuple[str, str | None, str | None, str | None]] = {
    '\u0621': ('\uFE80', None, None, None),              # ء
    '\u0622': ('\uFE81', '\uFE82', None, None),          # آ
    '\u0623': ('\uFE83', '\uFE84', None, None),          # أ
    '\u0624': ('\uFE85', '\uFE86', None, None),          # ؤ
    '\u0625': ('\uFE8D', '\uFE8E', None, None),          # إ -> ا (U+FE87/U+FE88 absent from font)
    '\u0626': ('\uFE89', '\uFE89', '\uFE8B', '\uFE8C'),  # ئ (U+FE8A absent from font)
    '\u0627': ('\uFE8D', '\uFE8E', None, None),          # ا
    '\u0628': ('\uFE8F', '\uFE90', '\uFE91', '\uFE92'),  # ب
    '\u0629': ('\uFE93', '\uFEEA', None, None),          # ة (U+FE94 absent from font)
    '\u062A': ('\uFE95', '\uFE96', '\uFE97', '\uFE98'),  # ت
    '\u062B': ('\uFE99', '\uFE9A', '\uFE9B', '\uFE9C'),  # ث
    '\u062C': ('\uFE9D', '\uFE9E', '\uFE9F', '\uFEA0'),  # ج
    '\u062D': ('\uFEA1', '\uFEA2', '\uFEA3', '\uFEA4'),  # ح
    '\u062E': ('\uFEA5', '\uFEA6', '\uFEA7', '\uFEA8'),  # خ
    '\u062F': ('\uFEA9', '\uFEAA', None, None),          # د
    '\u0630': ('\uFEAB', '\uFEAC', None, None),          # ذ
    '\u0631': ('\uFEAD', '\uFEAE', None, None),          # ر
    '\u0632': ('\uFEAF', '\uFEB0', None, None),          # ز
    '\u0633': ('\uFEB1', '\uFEB2', '\uFEB3', '\uFEB4'),  # س
    '\u0634': ('\uFEB5', '\uFEB6', '\uFEB7', '\uFEB8'),  # ش
    '\u0635': ('\uFEB9', '\uFEBA', '\uFEBB', '\uFEBC'),  # ص
    '\u0636': ('\uFEBD', '\uFEBE', '\uFEBF', '\uFEC0'),  # ض
    '\u0637': ('\uFEC1', '\uFEC2', '\uFEC3', '\uFEC4'),  # ط
    '\u0638': ('\uFEC5', '\uFEC6', '\uFEC7', '\uFEC8'),  # ظ
    '\u0639': ('\uFEC9', '\uFECA', '\uFECB', '\uFECC'),  # ع
    '\u063A': ('\uFECD', '\uFECE', '\uFECF', '\uFED0'),  # غ
    '\u0641': ('\uFED1', '\uFED2', '\uFED3', '\uFED4'),  # ف
    '\u0642': ('\uFED5', '\uFED6', '\uFED7', '\uFED8'),  # ق
    '\u0643': ('\uFB8E', '\uFB8F', '\uFB90', '\uFB91'),  # ك -> Farsi Keheh
    '\u0644': ('\uFEDD', '\uFEDE', '\uFEDF', '\uFEE0'),  # ل
    '\u0645': ('\uFEE1', '\uFEE2', '\uFEE3', '\uFEE4'),  # م
    '\u0646': ('\uFEE5', '\uFEE6', '\uFEE7', '\uFEE8'),  # ن
    '\u0647': ('\uFEE9', '\uFEEA', '\uFEEB', '\uFEEC'),  # ه
    '\u0648': ('\uFEED', '\uFEEE', None, None),          # و
    '\u0649': ('\uFEEF', '\uFEF0', None, None),          # ى
    '\u064A': ('\uFBFC', '\uFBFD', '\uFBFE', '\uFBFF'),  # ي -> Farsi Yeh
    '\u067E': ('\uFB56', '\uFB57', '\uFB58', '\uFB59'),  # پ
    '\u0686': ('\uFB7A', '\uFB7B', '\uFB7C', '\uFB7D'),  # چ
    '\u0698': ('\uFB8A', '\uFB8B', None, None),          # ژ
    '\u06A9': ('\uFB8E', '\uFB8F', '\uFB90', '\uFB91'),  # ک
    '\u06AF': ('\uFB92', '\uFB93', '\uFB94', '\uFB95'),  # گ
    '\u06C0': ('\u06C0', '\uFEEA\u0654', None, None),    # ۀ (joined -> final ه + combining hamza)
    '\u06CC': ('\uFBFC', '\uFBFD', '\uFBFE', '\uFBFF'),  # ی
}

# Only emit glyphs guaranteed to exist in persian_font.gfx (131/131 presentation forms).
LAM_ALEF: dict[str, tuple[str, str]] = {
    '\u0622': ('\uFEF5', '\uFEE0\uFE82'),  # U+FEF6 absent from font -> medial ل + final آ
    '\u0623': ('\uFEDF\uFE84', '\uFEF8'),  # U+FEF7 absent from font -> initial ل + final أ
    '\u0625': ('\uFEFB', '\uFEFC'),        # U+FEF9/U+FEFA absent from font -> لا ligature
    '\u0627': ('\uFEFB', '\uFEFC'),
}

DIACRITICS = set('\u064B\u064C\u064D\u064E\u064F\u0650\u0651\u0652\u0653\u0654\u0655\u0670')
SUPPORTED_DIACRITICS = set('\u064B\u064E\u064F\u0650\u0651\u0652\u0654')
UNSUPPORTED_DIACRITICS = DIACRITICS - SUPPORTED_DIACRITICS
ARABIC_DIGIT_MAP = str.maketrans('٠١٢٣٤٥٦٧٨٩', '۰۱۲۳۴۵۶۷۸۹')
# Tatweel (U+0640) is excluded because the pack's reshaper does not join across it.
DUAL_JOIN = {k for k, v in SHAPES.items() if v[2] is not None}
# Hamza (U+0621) is included so شیء shapes to ﺀﯿﺷ, matching the pack byte-for-byte.
RIGHT_JOIN = {k for k, v in SHAPES.items() if v[1] is not None} | {'\u0621'}

MIRROR_MAP = str.maketrans('()[]«»', ')(][»«')
# Match nested ~BLIP_~1~~ first, then regular ~...~ tags, then @mentions and #hashtags.
PROTECTED_RE = re.compile(r'(~[A-Za-z0-9_]+~[0-9]+[a-z$]*~~|~[^~\r\n]+~|[@#][A-Za-z0-9_]+)')
# Keep multi-word / accented Latin runs together while keeping Persian decimal/thousands
# separators (٫, ٬) outside LTR_RE so UBA-reversed numeric spans round-trip accurately.
_LATIN_CHAR = r"[A-Za-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u024F0-9]"
_LTR_ATOM = rf"{_LATIN_CHAR}+(?:[._:/'+\-&]{_LATIN_CHAR}+)*"
LTR_RE = re.compile(rf"({_LTR_ATOM}(?:(?:,[ \xa0]*|[ \xa0]+&[ \xa0]+|[ \xa0]+){_LTR_ATOM})*|[\u0660-\u0669\u06F0-\u06F9]+)")
_HEX_HASH_RE = re.compile(r'^(?:0[xX])?([0-9a-fA-F]{1,8})$')


def _parse_hash(raw_hash: str) -> tuple[int, str] | None:
    m = _HEX_HASH_RE.match(raw_hash)
    if not m:
        return None
    val = int(m.group(1), 16)
    return val, f'{val:08x}'

_PRES_INFO: dict[str, tuple[str | None, str, bool]] = {}
for _cp in list(range(0xFB50, 0xFE00)) + list(range(0xFE70, 0xFF00)):
    _ch = chr(_cp)
    _name = unicodedata.name(_ch, '')
    _base = unicodedata.normalize('NFKC', _ch)
    if not _base:
        continue
    if 'INITIAL FORM' in _name:
        _form = 'INITIAL'
    elif 'MEDIAL FORM' in _name:
        _form = 'MEDIAL'
    elif 'FINAL FORM' in _name:
        _form = 'FINAL'
    elif 'ISOLATED FORM' in _name:
        _form = 'ISOLATED'
    else:
        _form = None
    _PRES_INFO[_ch] = (_form, _base, _base[-1] in DUAL_JOIN)

# Treat standalone U+06C0 (ۀ) as isolated so raw visual-LTR U+06C0 U+FEDD
# (logical isolated ل + ۀ, e.g. d029025c in v1.0.0) recovers a ZWNJ and
# round-trips verbatim, while normal logical input (e.g. خانۀ من) joins cleanly.
_PRES_INFO['\u06C0'] = ('ISOLATED', '\u06C0', False)


def _has_rtl_visual(s: str) -> bool:
    for ch in s:
        cp = ord(ch)
        if 0xFB50 <= cp <= 0xFEFF:
            return True
        if ch == '\u06C0' or (0x0600 <= cp <= 0x06FF and ch not in SHAPES):
            return True
    return False


def decode_seg(s: str) -> str:
    if not s or not _has_rtl_visual(s):
        return s
    parts = LTR_RE.split(s)
    logical_chars: list[str] = []
    for idx in range(len(parts) - 1, -1, -1):
        p = parts[idx]
        if not p:
            continue
        if idx % 2 == 1:
            logical_chars.extend(p)
        else:
            logical_chars.extend(reversed(p.translate(MIRROR_MAP)))
    out: list[str] = []
    last_ends_dual_break = False
    for ch in logical_chars:
        info = _PRES_INFO.get(ch)
        if info is not None:
            form, base, ends_dual = info
            if last_ends_dual_break and form in ('INITIAL', 'ISOLATED'):
                out.append('\u200c')
            out.append(base)
            last_ends_dual_break = (form in ('FINAL', 'ISOLATED') and ends_dual)
        elif ch in DIACRITICS:
            out.append(ch)
        else:
            out.append(ch)
            last_ends_dual_break = False
    return ''.join(out)


def decode_line(raw: str) -> str:
    parts = PROTECTED_RE.split(raw)
    out: list[str] = []
    for idx, p in enumerate(parts):
        if not p:
            continue
        if idx % 2 == 1:
            out.append(p)
        else:
            out.append(decode_seg(p))
    return ''.join(out)


def shape_logical(s: str) -> str:
    chars = [ch for ch in s if ch not in UNSUPPORTED_DIACRITICS]
    n = len(chars)
    out: list[str] = []
    i = 0
    while i < n:
        ch = chars[i]
        if ch == '\u200c':
            i += 1
            continue
        if ch not in SHAPES:
            out.append(ch)
            i += 1
            continue
        p = i - 1
        while p >= 0 and chars[p] in DIACRITICS:
            p -= 1
        prev_joins = (p >= 0 and chars[p] in DUAL_JOIN)
        if ch == '\u0644' and i + 1 < n and chars[i + 1] in LAM_ALEF:
            lig = LAM_ALEF[chars[i + 1]]
            out.append(lig[1] if prev_joins else lig[0])
            i += 2
            continue
        q = i + 1
        while q < n and chars[q] in DIACRITICS:
            q += 1
        next_joins = (q < n and chars[q] in RIGHT_JOIN)
        iso, fin, ini, med = SHAPES[ch]
        if prev_joins and next_joins and med is not None:
            out.append(med)
        elif prev_joins and fin is not None:
            out.append(fin)
        elif next_joins and ini is not None:
            out.append(ini)
        else:
            out.append(iso)
        i += 1
    return ''.join(out)


def encode_seg(s: str) -> str:
    if not s or not any('\u0600' <= c <= '\u06FF' for c in s):
        return s
    s = s.translate(ARABIC_DIGIT_MAP)
    shaped = shape_logical(s)
    parts = LTR_RE.split(shaped)
    out: list[str] = []
    for idx in range(len(parts) - 1, -1, -1):
        p = parts[idx]
        if not p:
            continue
        if idx % 2 == 1:
            out.append(p)
        else:
            out.append(p.translate(MIRROR_MAP)[::-1])
    return ''.join(out)


def encode_line(logical: str) -> str:
    parts = PROTECTED_RE.split(logical)
    out: list[str] = []
    for idx, p in enumerate(parts):
        if not p:
            continue
        if idx % 2 == 1:
            out.append(p)
        else:
            out.append(encode_seg(p))
    return ''.join(out)


def _read_subtitles_bytes(path: pathlib.Path) -> tuple[bytes, bytes | None]:
    """Return (subtitles.tsv bytes, persian_font.gfx bytes or None)."""
    if path.suffix.lower() == '.tsv':
        return path.read_bytes(), None
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        if 'subtitles.tsv' in names:
            font = zf.read('persian_font.gfx') if 'persian_font.gfx' in names else None
            return zf.read('subtitles.tsv'), font
        if 'persian_subtitles.zip' in names:
            inner_bytes = zf.read('persian_subtitles.zip')
            with zipfile.ZipFile(io.BytesIO(inner_bytes)) as z2:
                inner_names = set(z2.namelist())
                if 'subtitles.tsv' in inner_names:
                    font = z2.read('persian_font.gfx') if 'persian_font.gfx' in inner_names else None
                    return z2.read('subtitles.tsv'), font
    raise FileNotFoundError(f'Could not find subtitles.tsv inside {path}')


def load_subtitles_raw(path: pathlib.Path, *, strict: bool = False) -> tuple[list[tuple[str, str]], dict[str, str]]:
    tsv_bytes, _ = _read_subtitles_bytes(path)
    text = tsv_bytes.decode('utf-8', errors='strict' if strict else 'replace')
    if text.startswith('\ufeff'):
        text = text[1:]
    ordered: list[tuple[str, str]] = []
    mapping: dict[str, str] = {}
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line or line[0] in ('#', ';'):
            continue
        if '\t' not in line:
            if strict:
                raise ValueError(f'malformed row without TAB on line {lineno} of {path}')
            continue
        h, v = line.split('\t', 1)
        parsed = _parse_hash(h)
        if strict and parsed is None:
            raise ValueError(
                f'invalid hash {h!r} on line {lineno} of {path} '
                '(expected 1-8 hex digits, optional 0x prefix)'
            )
        ordered.append((h, v))
        mapping[parsed[1] if parsed is not None else h.strip().lower()] = v
    return ordered, mapping


def cmd_decode(args: argparse.Namespace) -> int:
    t0 = time.perf_counter()
    ordered_raw, raw_map = load_subtitles_raw(pathlib.Path(args.inp))
    print(f'Loaded {len(ordered_raw):,} raw entries ({time.perf_counter() - t0:.1f}s)')

    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_name(out_path.name + '.tmp')
    t1 = time.perf_counter()

    if args.en_fa:
        en_fa_path = pathlib.Path(args.en_fa)
        written = 0
        missing = 0
        with en_fa_path.open('r', encoding='utf-8-sig', errors='replace') as fin, \
             tmp_path.open('w', encoding='utf-8', newline='\n') as fout:
            for lineno, line in enumerate(fin, 1):
                stripped = line.rstrip('\r\n')
                parts = stripped.split('\t')
                if lineno == 1 and parts[0].strip().lower() == 'hash':
                    fout.write(stripped + '\n')
                    continue
                if len(parts) != 4:
                    continue
                h, cat, en, orig_fa = parts
                parsed = _parse_hash(h)
                raw = raw_map.get(parsed[1] if parsed is not None else h.strip().lower())
                if raw is None:
                    missing += 1
                    fa_out = orig_fa
                else:
                    fa_out = decode_line(raw)
                fout.write(f'{h}\t{cat}\t{en}\t{fa_out}\n')
                written += 1
        tmp_path.replace(out_path)
        print(
            f'Wrote {written:,} paired rows to {out_path} ({out_path.stat().st_size:,} bytes) '
            f'in {time.perf_counter() - t1:.1f}s (missing={missing})'
        )
        return 0

    with tmp_path.open('w', encoding='utf-8', newline='\n') as fout:
        for h, raw in ordered_raw:
            fout.write(f'{h}\t{decode_line(raw)}\n')
    tmp_path.replace(out_path)
    print(
        f'Wrote {len(ordered_raw):,} decoded rows to {out_path} ({out_path.stat().st_size:,} bytes) '
        f'in {time.perf_counter() - t1:.1f}s'
    )
    return 0


def cmd_encode(args: argparse.Namespace) -> int:
    if args.out_zip and not args.base_zip:
        print('Error: --out-zip requires --base-zip containing persian_font.gfx', file=sys.stderr)
        return 2
    if args.out_zip and pathlib.Path(args.out).resolve() == pathlib.Path(args.out_zip).resolve():
        print('Error: --out and --out-zip must be different paths', file=sys.stderr)
        return 2

    t0 = time.perf_counter()
    in_path = pathlib.Path(args.inp)
    edits: dict[int, tuple[str, str]] = {}
    skipped_malformed = 0
    saw_data_line = False
    with in_path.open('r', encoding='utf-8-sig', errors='replace') as f:
        for lineno, line in enumerate(f, 1):
            stripped = line.rstrip('\r\n')
            if not stripped or stripped[0] in ('#', ';'):
                continue
            parts = stripped.split('\t')
            if not saw_data_line:
                saw_data_line = True
                if parts[0].strip().lower() == 'hash':
                    continue
            if len(parts) == 4:
                raw_h, logical = parts[0], parts[3]
            elif len(parts) == 2:
                raw_h, logical = parts[0], parts[1]
            else:
                skipped_malformed += 1
                continue
            parsed = _parse_hash(raw_h)
            if parsed is None:
                print(
                    f'Error: invalid hash {raw_h!r} on line {lineno} of {in_path} '
                    '(expected 1-8 hex digits, optional 0x prefix)',
                    file=sys.stderr,
                )
                return 2
            key_int, norm_h = parsed
            edits[key_int] = (norm_h, logical)
    if skipped_malformed:
        print(f'Warning: skipped {skipped_malformed:,} malformed row(s) in {in_path}', file=sys.stderr)
    print(f'Loaded {len(edits):,} logical UTF-8 rows from {in_path} ({time.perf_counter() - t0:.1f}s)')

    t1 = time.perf_counter()
    out_rows: list[tuple[int, str]] = []
    font_bytes: bytes | None = None
    updated = 0
    added = 0
    if args.base_zip:
        base_path = pathlib.Path(args.base_zip)
        raw_bytes, font_bytes = _read_subtitles_bytes(base_path)
        if args.out_zip and font_bytes is None:
            print(f'Error: {base_path} does not contain persian_font.gfx required by --out-zip', file=sys.stderr)
            return 2
        text = raw_bytes.decode('utf-8', errors='replace')
        if text.startswith('\ufeff'):
            text = text[1:]
        seen: set[int] = set()
        for line in text.splitlines():
            if not line or line[0] in ('#', ';') or '\t' not in line:
                continue
            h, raw_v = line.split('\t', 1)
            parsed = _parse_hash(h)
            if parsed is None:
                continue
            key_int, _ = parsed
            if key_int in seen:
                print(
                    f'Warning: duplicate hash 0x{key_int:08x} in {base_path}; keeping first entry',
                    file=sys.stderr,
                )
                continue
            seen.add(key_int)
            if key_int in edits:
                out_rows.append((key_int, f'{h}\t{encode_line(edits[key_int][1])}'))
                updated += 1
            else:
                out_rows.append((key_int, f'{h}\t{raw_v}'))
        for key_int, (norm_h, logical) in edits.items():
            if key_int not in seen:
                out_rows.append((key_int, f'{norm_h}\t{encode_line(logical)}'))
                added += 1
    else:
        for key_int, (norm_h, logical) in edits.items():
            out_rows.append((key_int, f'{norm_h}\t{encode_line(logical)}'))
            added += 1

    if added > 0:
        out_rows.sort(key=lambda item: item[0])
    out_lines = [line for _, line in out_rows]

    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_name(out_path.name + '.tmp')
    payload = ('\n'.join(out_lines) + '\n').encode('utf-8') if out_lines else b''
    tmp_path.write_bytes(payload)
    tmp_path.replace(out_path)
    print(
        f'Wrote {len(out_lines):,} encoded rows to {out_path} ({len(payload):,} bytes) '
        f'in {time.perf_counter() - t1:.1f}s (updated={updated:,}, added={added:,})'
    )

    if args.out_zip:
        assert font_bytes is not None
        out_zip = pathlib.Path(args.out_zip)
        out_zip.parent.mkdir(parents=True, exist_ok=True)
        tmp_zip = out_zip.with_name(out_zip.name + '.tmp')
        with zipfile.ZipFile(tmp_zip, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
            zout.writestr('subtitles.tsv', payload)
            zout.writestr('persian_font.gfx', font_bytes)
        tmp_zip.replace(out_zip)
        print(f'Wrote drop-in zip {out_zip} ({out_zip.stat().st_size:,} bytes)')
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    try:
        ordered_raw, _ = load_subtitles_raw(pathlib.Path(args.inp), strict=True)
    except (UnicodeDecodeError, ValueError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 2
    if not ordered_raw:
        print(f'Error: no subtitle entries found in {args.inp}', file=sys.stderr)
        return 2
    exact = 0
    mismatches: list[str] = []
    for h, raw in ordered_raw:
        dec = decode_line(raw)
        enc = encode_line(dec)
        if enc == raw:
            exact += 1
        else:
            mismatches.append(h)

    total = len(ordered_raw)
    pct = (100.0 * exact / total) if total else 100.0
    print(f'Round-trip: {exact:,} / {total:,} ({pct:.4f}%) | mismatches={len(mismatches)}')
    if mismatches:
        shown = mismatches[:20]
        print(f'Mismatched hashes ({len(shown)} shown): {shown}')
    if len(mismatches) <= args.allow_mismatches:
        print('VERIFY: PASS')
        return 0
    print(f'VERIFY: FAIL ({len(mismatches)} > --allow-mismatches {args.allow_mismatches})')
    return 2


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Decode and re-encode Scaleform visual-LTR Persian subtitles.tsv'
    )
    sub = parser.add_subparsers(dest='cmd', required=True)

    p_dec = sub.add_parser('decode', help='Decode subtitles.tsv (or zip) to logical UTF-8 TSV')
    p_dec.add_argument('--in', dest='inp', required=True, help='Input subtitles.tsv, persian_subtitles.zip, or release zip')
    p_dec.add_argument('--out', required=True, help='Output logical UTF-8 TSV path')
    p_dec.add_argument('--en-fa', default=None, help='Optional 4-column hash/category/english/persian TSV to pair by hash')

    p_enc = sub.add_parser('encode', help='Encode logical UTF-8 TSV back to Scaleform subtitles.tsv')
    p_enc.add_argument('--in', dest='inp', required=True, help='Input logical UTF-8 TSV (2 or 4 columns)')
    p_enc.add_argument('--out', required=True, help='Output Scaleform subtitles.tsv path')
    p_enc.add_argument('--base-zip', default=None, help='Optional base zip to preserve entry order and persian_font.gfx')
    p_enc.add_argument('--out-zip', default=None, help='Optional output persian_subtitles.zip path (requires --base-zip)')

    p_ver = sub.add_parser('verify', help='Verify byte-for-byte decode+encode round-trip on a subtitles.tsv or zip')
    p_ver.add_argument('--in', dest='inp', required=True, help='Input subtitles.tsv, persian_subtitles.zip, or release zip')
    p_ver.add_argument('--allow-mismatches', type=int, default=0, help='Maximum permitted mismatched lines (default: 0)')

    args = parser.parse_args()
    try:
        if args.cmd == 'decode':
            return cmd_decode(args)
        if args.cmd == 'encode':
            return cmd_encode(args)
        if args.cmd == 'verify':
            return cmd_verify(args)
    except (FileNotFoundError, zipfile.BadZipFile) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 2
    return 1


if __name__ == '__main__':
    sys.exit(main())
