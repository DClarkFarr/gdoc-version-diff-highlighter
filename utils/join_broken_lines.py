#!/usr/bin/env python3
import sys
import re

# Matches a pandoc custom-style span: [ ... ]{custom-style="X"}
SPAN = re.compile(r'\[([^\n\]]*(?:\\\][^\n\]]*)*)\]\{custom-style="[^"]+"\}')

def visible_text(s: str) -> str:
    """
    Convert a markdown line to 'visible' text by removing custom-style wrappers.
    Keeps the inner text.
    """
    def unescape_brackets(t: str) -> str:
        return t.replace(r'\[', '[').replace(r'\]', ']').replace(r'\\', '\\')

    def repl(m: re.Match) -> str:
        return unescape_brackets(m.group(1))

    s2 = SPAN.sub(repl, s)
    # also remove remaining attribute-ish junk if any (rare)
    return s2

END_PARA = re.compile(r'[.!?…"”"\']\s*$')  # strong paragraph endings
START_CONT = re.compile(r'^\s*([a-z]|[,.;:!?—\)])')  # likely continuation (lowercase or punctuation)

def should_join(prev_line: str, next_line: str) -> bool:
    # If either is intentionally blank, do not join
    if prev_line.strip() == "" or next_line.strip() == "":
        return False

    prev_vis = visible_text(prev_line).rstrip()
    next_vis = visible_text(next_line).lstrip()

    # If prev visibly ends a sentence/para, do NOT join
    if END_PARA.search(prev_vis):
        return False

    # If next visibly looks like a fresh paragraph start (capital letter) do NOT join
    # (We only join when next looks like continuation.)
    if not START_CONT.search(next_vis):
        return False

    return True

def main():
    lines = sys.stdin.read().splitlines(True)  # keep \n
    out = []
    for line in lines:
        if not out:
            out.append(line)
            continue

        prev = out[-1]

        if prev.endswith("\n"):
            prev_no_nl = prev[:-1]
            # attempt join across the newline boundary
            if should_join(prev_no_nl, line):
                # join with single space (unless prev already ends with space)
                left = prev_no_nl.rstrip()
                right = line.lstrip()
                joiner = "" if left.endswith((" ", "\t")) else " "
                out[-1] = left + joiner + right
                continue

        out.append(line)

    text = "".join(out)

    # Remove trailing spaces at end of lines (especially "two-space hardbreak" markers)
    text = re.sub(r'[ \t]+\n', '\n', text)


    # split lines and append empty line
    lines = text.splitlines()
    out=[]
    for i,line in enumerate(lines):
        out.append(line)
        # If this line is non-empty and next line is non-empty, insert a blank line
        if line.strip() and i+1 < len(lines) and lines[i+1].strip():
            out.append('')
    text = '\n'.join(out) + '\n'

    # write
    sys.stdout.write(text)

if __name__ == "__main__":
    main()
