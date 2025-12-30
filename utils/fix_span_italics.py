#!/usr/bin/env python3
import re
import sys
from typing import Optional, Tuple

STYLE_PAT = re.compile(r'^\{custom-style="[^"]+"\}')

def count_unescaped_char(s: str, ch: str) -> int:
    # count occurrences of ch not preceded by backslash
    # works for '*' and '_'
    pat = re.compile(rf'(?<!\\){re.escape(ch)}')
    return len(pat.findall(s))

def add_char_at_end_preserve_ws(s: str, ch: str) -> str:
    # Insert ch before trailing whitespace
    m = re.search(r'\s*$', s)
    i = m.start() if m else len(s)
    return s[:i] + ch + s[i:]

def add_char_at_start_preserve_ws(s: str, ch: str) -> str:
    # Insert ch after leading whitespace
    m = re.match(r'^\s*', s)
    i = m.end() if m else 0
    return s[:i] + ch + s[i:]

def is_unescaped_char_at_pos(s: str, idx: int, ch: str) -> bool:
    if idx < 0 or idx >= len(s) or s[idx] != ch:
        return False
    # escaped if preceded by backslash
    return not (idx > 0 and s[idx - 1] == '\\')

def fix_marker_in_span_text(text: str, ch: str) -> str:
    """
    Fix odd-count emphasis markers inside bracket content.
    Rule (same as before):
      - If core ends with marker and does not start with marker: add at beginning
      - Else: add at end
    """
    n = count_unescaped_char(text, ch)
    if n % 2 == 0:
        return text

    leading_ws = re.match(r'^\s*', text).end()
    trailing_ws_start = re.search(r'\s*$', text).start()
    core = text[leading_ws:trailing_ws_start]

    starts = is_unescaped_char_at_pos(core, 0, ch)
    ends = is_unescaped_char_at_pos(core, len(core) - 1, ch)

    if ends and not starts:
        return add_char_at_start_preserve_ws(text, ch)
    else:
        return add_char_at_end_preserve_ws(text, ch)

def fix_markers_in_span_text(text: str) -> str:
    """
    Apply fixes for both '*' and '_' independently.
    Order matters a bit; doing '*' first then '_' is fine.
    """
    text = fix_marker_in_span_text(text, '*')
    text = fix_marker_in_span_text(text, '_')
    return text

def find_span_at(line: str, i: int) -> Optional[Tuple[int, int, str]]:
    """
    If line[i] is '[', parse:
        [ ... ]{custom-style="..."}
    respecting escaped closing brackets \]
    Return (start, end_exclusive, replacement_span) or None.
    """
    if i >= len(line) or line[i] != '[':
        return None

    # Find closing ']' that is not escaped
    j = i + 1
    while j < len(line):
        if line[j] == ']' and not (j > 0 and line[j - 1] == '\\'):
            break
        j += 1
    else:
        return None

    content = line[i + 1 : j]

    # style must follow immediately
    rest = line[j + 1 :]
    m = STYLE_PAT.match(rest)
    if not m:
        return None

    style = m.group(0)
    span_end = j + 1 + m.end()

    fixed = fix_markers_in_span_text(content)
    if fixed == content:
        return (i, span_end, line[i:span_end])

    new_span = f'[{fixed}]{style}'
    return (i, span_end, new_span)

def process_line(line: str) -> str:
    out = []
    i = 0
    while i < len(line):
        if line[i] == '[':
            parsed = find_span_at(line, i)
            if parsed is not None:
                _, end, new_span = parsed
                out.append(new_span)
                i = end
                continue
        out.append(line[i])
        i += 1
    return ''.join(out)

def main():
    inp = sys.stdin.read().splitlines(True)  # keep newlines

    text = ''
    for line in inp:
        text += process_line(line)

    # Remove spaces between closing bracket and style
    text = re.sub(
    r'(\s+)(\])',
        r'\2',
        text
    )

    sys.stdout.write(text)

if __name__ == "__main__":
    main()
