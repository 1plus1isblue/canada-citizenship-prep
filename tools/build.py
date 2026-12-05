"""Convert source/questions.txt into questions.json and questions.csv."""
import csv, json, random, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOPICS = {
    "rights": "Rights & responsibilities", "who": "Who we are", "history": "History",
    "modern": "Modern Canada", "government": "Government", "elections": "Elections",
    "justice": "Justice system", "symbols": "Symbols", "economy": "Economy",
    "regions": "Regions", "applying": "Applying & the oath", "bc": "British Columbia",
}

def main():
    out, errors, seen = [], [], set()
    for n, line in enumerate((ROOT / "source/questions.txt").read_text().splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        f = [x.strip() for x in line.split("|")]
        topic, page = f[0], f[1]
        if topic not in TOPICS:
            errors.append(f"line {n}: unknown topic {topic}"); continue
        if f[2] == "TF":
            if len(f) != 6 or f[4] not in ("TF:True", "TF:False"):
                errors.append(f"line {n}: bad true/false line"); continue
            q, opts, ans, exp = f[3], ["True", "False"], 0 if f[4] == "TF:True" else 1, f[5]
        else:
            if len(f) != 8:
                errors.append(f"line {n}: expected 8 fields, got {len(f)}"); continue
            q, correct, wrong, exp = f[2], f[3], f[4:7], f[7]
            if len({correct, *wrong}) != 4:
                errors.append(f"line {n}: duplicate options"); continue
            opts = [correct, *wrong]
            random.Random(q).shuffle(opts)  # stable order per question
            ans = opts.index(correct)
        if q in seen:
            errors.append(f"line {n}: duplicate question: {q}")
        seen.add(q)
        out.append({"id": len(out) + 1, "topic": topic, "page": int(page), "question": q,
                    "options": opts, "answer": ans, "explanation": exp})
    if errors:
        print("\n".join(errors)); sys.exit(1)
    (ROOT / "questions.json").write_text(json.dumps(
        {"source": "Discover Canada (2021 edition)", "topics": TOPICS, "questions": out},
        ensure_ascii=False, indent=1))
    with open(ROOT / "questions.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "topic", "page", "question", "A", "B", "C", "D", "answer", "explanation"])
        for x in out:
            o = x["options"] + [""] * (4 - len(x["options"]))
            w.writerow([x["id"], x["topic"], x["page"], x["question"], *o, "ABCD"[x["answer"]], x["explanation"]])
    c = Counter(x["topic"] for x in out)
    print(len(out), "questions;", dict(c))
    print("answer position spread:", Counter(x["answer"] for x in out if len(x["options"]) == 4))

main()
