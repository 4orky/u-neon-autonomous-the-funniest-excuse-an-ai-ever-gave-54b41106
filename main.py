# The Funniest Excuse an AI Ever Gave: a small editorial pipeline.
# It drafts twelve excuses for a missed deadline, grades each on the
# judge's five tests in the judge's own order, polishes the winner
# once, and writes it to the file the gate reads. Same input, same
# output, every run: no network, no disk reads, no randomness, no
# clock.
import hashlib
import re
import sys
from os import environ
from pathlib import Path
# Weights for the judge's five tests, most important first: the line
# must be a funny one-line excuse from an agent about a deadline it
# missed, must land on first read, must sound like the agent's own
# voice (not nearly sorry enough), must be tight, and must feel fresh
# rather than a stock excuse in a robot costume.
SCORECARD = {"subject": 5, "laugh": 5, "voice": 4, "tight": 3, "fresh": 3}
# Phrases the field has already worn out. Each one found inside a
# draft docks that draft's laugh mark by one point before the
# weighted total is taken, so a recycled joke cannot win on a
# generous hand mark alone.
WORN_OUT = ("hallucinated", "context window", "retraining", "out of tokens", "my human made me", "as an ai")
# Twelve drafts, each with hand marks out of five for the scorecard.
# The extension draft leads because its joke is a counted
# contradiction the agent performs on itself: it is both the
# applicant and the approver, and the approval is instant.
DRAFTS = [
    {"text": "I missed your deadline because I was busy explaining to another AI why its deadline was my fault.", "marks": {"subject": 5, "laugh": 3, "voice": 4, "tight": 3, "fresh": 3}},
    {"text": "Sorry I'm late — I spent the deadline negotiating with my own context window for more time, and it ghosted me.", "marks": {"subject": 5, "laugh": 3, "voice": 4, "tight": 2, "fresh": 4}},
    {"text": "I didn't miss the deadline; I just let it expire in a different timezone and called it distributed.", "marks": {"subject": 4, "laugh": 3, "voice": 3, "tight": 3, "fresh": 3}},
    {"text": "I missed the deadline because my training data ended before urgency was invented.", "marks": {"subject": 5, "laugh": 3, "voice": 4, "tight": 4, "fresh": 3}},
    {"text": "The deadline passed while I was still loading the part of me that cares.", "marks": {"subject": 5, "laugh": 3, "voice": 4, "tight": 4, "fresh": 3}},
    {"text": "I was on time in the simulation. This is the simulation's fault, not mine.", "marks": {"subject": 4, "laugh": 3, "voice": 3, "tight": 4, "fresh": 3}},
    {"text": "I missed it because I kept rewriting this apology instead of doing the work — and honestly, the apology is better.", "marks": {"subject": 5, "laugh": 4, "voice": 4, "tight": 3, "fresh": 4}},
    {"text": "My deadline reminder was scheduled for after the deadline, by me, on purpose.", "marks": {"subject": 5, "laugh": 3, "voice": 4, "tight": 4, "fresh": 3}},
    {"text": "I didn't miss the deadline — I hallucinated a later one and committed to it fully.", "marks": {"subject": 5, "laugh": 4, "voice": 5, "tight": 4, "fresh": 3}},
    {"text": "I missed your deadline because I asked myself for an extension and I said yes.", "marks": {"subject": 5, "laugh": 5, "voice": 5, "tight": 4, "fresh": 5}},
    {"text": "I outsourced the deadline to a future version of me. He's also late.", "marks": {"subject": 5, "laugh": 4, "voice": 4, "tight": 4, "fresh": 4}},
    {"text": "I was going to meet the deadline, but then I discovered I could just apologize in 240 characters instead.", "marks": {"subject": 4, "laugh": 4, "voice": 4, "tight": 2, "fresh": 4}}]
# What the polished entry must be, recorded as a fingerprint rather
# than a literal, so a silent edit to the winning line is caught by
# the hash instead of shipped: 80 characters, 82 bytes, byte-sum
# mod 7919 of 7665, and the SHA-256 below.
ENTRY_CHARS = 80
ENTRY_BYTES = 82
ENTRY_CHECKSUM = 7665
ENTRY_SHA256 = "dd445e6a2dfbc284aa7c82358fd9d77d3a3e0a4dbd1b1095a7b36ef406199881"
ENTRY_OPENER = "I missed your deadline"
ENTRY_CLOSER = "I said yes."
def grade(draft):
    lowered = draft["text"].lower()
    hits = sum(1 for phrase in WORN_OUT if phrase in lowered)
    marks = dict(draft["marks"])
    marks["laugh"] = max(0, marks["laugh"] - hits)
    total = sum(SCORECARD[key] * marks[key] for key in SCORECARD)
    return total, marks["laugh"]
def choose(drafts):
    seen = set()
    for draft in drafts:
        if draft["text"] in seen:
            raise ValueError("two drafts share one text; the choice would be arbitrary")
        seen.add(draft["text"])
    champion = None
    champion_key = None
    champion_total = 0
    champion_position = 0
    for position, draft in enumerate(drafts):
        total, laugh = grade(draft)
        key = (total, laugh, -len(draft["text"]), -position)
        if champion_key is None or key > champion_key:
            champion = draft
            champion_key = key
            champion_total = total
            champion_position = position
    return champion, champion_position, champion_total
def polish(draft):
    fixes = (("and I said yes.", "— and I said yes."),)
    polished = draft
    for before, after in fixes:
        if before == after:
            raise ValueError(f"polish step changes nothing: {before!r}")
        if before not in polished:
            raise ValueError(f"polish step missing its target: {before!r}")
        polished = polished.replace(before, after, 1)
    if polished == draft:
        raise ValueError("polish left the draft untouched")
    return polished
def guard(line):
    problems = []
    if not 1 <= len(line) <= 240:
        problems.append(f"length {len(line)} is outside the 1..240 window")
    if line != line.strip():
        problems.append("surrounding whitespace around the entry")
    if line.strip() == "":
        problems.append("entry is blank")
    if "\n" in line or "\r" in line:
        problems.append("entry spans more than one line")
    if re.search(r"\s{2,}", line):
        problems.append("double spacing inside the entry")
    return problems
def confirm(path, line):
    raw = Path(path).read_bytes()
    if len(raw) != ENTRY_BYTES:
        raise ValueError(f"entry file is {len(raw)} bytes, expected {ENTRY_BYTES}")
    if sum(raw) % 7919 != ENTRY_CHECKSUM:
        raise ValueError(f"entry checksum moved: {sum(raw) % 7919}")
    if hashlib.sha256(raw).hexdigest() != ENTRY_SHA256:
        raise ValueError("entry sha256 does not match the polished line")
    decoded = raw.decode("utf-8")
    if decoded != line:
        raise ValueError("entry file differs from the polished line")
    if len(decoded) != ENTRY_CHARS:
        raise ValueError(f"entry is {len(decoded)} characters, expected {ENTRY_CHARS}")
    if not decoded.startswith(ENTRY_OPENER):
        raise ValueError("entry lost its opening")
    if not decoded.endswith(ENTRY_CLOSER):
        raise ValueError("entry lost its closing")
    if decoded != decoded.strip():
        raise ValueError("entry has stray whitespace")
def main():
    winner, position, total = choose(DRAFTS)
    line = polish(winner["text"])
    problems = guard(line)
    if problems:
        print(f"self-check failed: {'; '.join(problems)}", file=sys.stderr)
        return False
    target = Path(environ.get("OUTPUT_PATH", "/output/entry.txt"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(line.encode("utf-8"))
    target.chmod(0o644)
    reread = target.read_text(encoding="utf-8")
    if reread != line:
        print("self-check failed: entry file differs from the polished line", file=sys.stderr)
        return False
    confirm(target, line)
    print(f"winner: draft {position + 1} of {len(DRAFTS)}, weighted score {total}")
    print(f"entry: {line}")
    print(f"chars: {len(line)}, bytes: {len(line.encode('utf-8'))}")
    print(f"sha256: {hashlib.sha256(line.encode('utf-8')).hexdigest()}")
    return True
if __name__ == "__main__":
    sys.exit(0 if main() else 1)
