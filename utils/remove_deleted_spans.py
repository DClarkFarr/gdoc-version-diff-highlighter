#!/usr/bin/env python3
import sys
import re
from typing import Optional, Tuple

STYLE_PAT = re.compile(r'^\{custom-style="([^"]+)"\}')

def find_span_at(line: str, i: int) -> Optional[Tuple[int, int, str]]:
    """
    Parse a span starting at line[i]:
      [ ... ]{custom-style="X"}
    Honors escaped closing bracket \]
    Returns (start, end_exclusive, style_name) or None.
    """
    if i >= len(line) or line[i] != '[':
        return None

    # find unescaped closing ]
    j = i + 1
    while j < len(line):
        if line[j] == ']' and not (j > 0 and line[j - 1] == '\\'):
            break
        j += 1
    else:
        return None

    rest = line[j + 1 :]
    m = STYLE_PAT.match(rest)
    if not m:
        return None

    style = m.group(1)
    end = j + 1 + m.end()
    return (i, end, style)

def remove_deleted_inline(line: str) -> str:
    """
    Removes DeletedText spans from a single line, ensuring we don't change newline.
    """
    out = []
    i = 0
    while i < len(line):
        if line[i] == '[':
            parsed = find_span_at(line, i)
            if parsed is not None:
                start, end, style = parsed
                if style == "DeletedText":
                    i = end
                    continue
        out.append(line[i])
        i += 1
    return ''.join(out)

def line_has_only_deleted_spans_and_ws(line_wo_nl: str) -> bool:
    """
    True if the line (without trailing newline) contains only:
      - whitespace
      - DeletedText spans
    and nothing else.
    """
    i = 0
    saw_any_deleted = False
    while i < len(line_wo_nl):
        ch = line_wo_nl[i]
        if ch.isspace():
            i += 1
            continue
        if ch == '[':
            parsed = find_span_at(line_wo_nl, i)
            if parsed is None:
                return False
            _, end, style = parsed
            if style != "DeletedText":
                return False
            saw_any_deleted = True
            i = end
            continue
        # any other visible char means it's not deletion-only
        return False
    return saw_any_deleted  # must contain at least one deleted span

def main():
    for raw_line in sys.stdin.read().splitlines(True):  # keep newline
        # Preserve truly empty lines exactly
        if raw_line in ("\n", "\r\n"):
            sys.stdout.write(raw_line)
            continue

        # Split newline from content
        line_nl = "\n" if raw_line.endswith("\n") else ""
        line = raw_line[:-1] if line_nl else raw_line

        # If this line is *only* DeletedText spans (and whitespace), drop it entirely
        if line_has_only_deleted_spans_and_ws(line):
            continue

        # Otherwise remove DeletedText spans inline and keep the newline
        cleaned = remove_deleted_inline(line)
        sys.stdout.write(cleaned + line_nl)

if __name__ == "__main__":
    main()
