"""Pin each question to the exact guide page (left or right half of its two-page spread).

The guide PDF is made of two-page spreads, so a citation like "p. 28" may really be on p. 29.
For each question, this scores the words of the question, answer and explanation against the
text on each half of the spread and rewrites the page number in source/questions.txt.
Needs pypdf: python3 tools/locate_pages.py path/to/discover.pdf
"""
import re, sys
from pathlib import Path
import pypdf

ROOT = Path(__file__).resolve().parent.parent
STOP = set("the a an of and or to in on for by with is are was were be been that this which who what when where how why its it as at from into their there these those than then most more about after before between during under over until each other some such only also not but all any can has have had his her they them you your our we us one two three four five canada canadian canadians".split())
words = lambda s: {w for w in re.findall(r"[a-zà-ÿ0-9'’-]{3,}", s.lower()) if w not in STOP}


def halves(reader, left):
    text = {left: [], left + 1: []}
    page = reader.pages[left - 1]
    split = float(page.mediabox[2]) / 2
    def visit(t, cm, tm, fd, fs):
        if t.strip():
            text[left if tm[4] * cm[0] + cm[4] < split else left + 1].append(t)
    page.extract_text(visitor_text=visit)
    return {k: words(" ".join(v)) for k, v in text.items()}


def main(pdf):
    reader, cache = pypdf.PdfReader(pdf), {}
    path = ROOT / "source/questions.txt"
    out, moved = [], 0
    for line in path.read_text().splitlines():
        f = line.split("|")
        if line.startswith("#") or len(f) < 6 or not f[1].isdigit():
            out.append(line); continue
        page = int(f[1]); left = page - (page % 2)
        if left < 2 or float(reader.pages[left - 1].mediabox[2]) < 1000:
            out.append(line); continue
        if left not in cache:
            cache[left] = halves(reader, left)
        if f[2] == "TF":
            q, ans, exp = f[3], "", f[5]
        else:
            q, ans, exp = f[2], f[3], f[7]
        key = words(q) | words(ans)
        score = {p: 2 * len(key & ws) + len(words(exp) & ws) for p, ws in cache[left].items()}
        best = max(score, key=score.get)
        if score[best] > score[page if page in score else left] and best != page:
            f[1] = str(best); moved += 1
        out.append("|".join(f))
    path.write_text("\n".join(out) + "\n")
    print(f"moved {moved} citations to the other half of their spread")


main(sys.argv[1])
