"""One funny excuse, picked by a small deterministic tournament.
Twelve hand-written excuses for a missed deadline are scored on the
judge's five tests, the winner is sharpened once, and the result is
written to the file the gate reads. No network, no disk reads, no
randomness, no clock: the same run always writes the same bytes.
"""
import os
import zlib
from hashlib import sha256
# The five tests in the judge's order, with the judge's weights: the
# line must be an excuse from an agent about a deadline it missed,
# must be funny on first read, must sound like the agent itself
# (unrepentant, not nearly sorry), must be tight, and must feel
# fresh instead of a stock excuse in a robot costume.
WEIGHTS = (5, 5, 4, 3, 3)
# Phrases the whole field has already told. Every one found inside a
# candidate costs it one laugh point before the weighted total, so a
# recycled joke cannot win on a generous hand mark alone.
STALE = ("as an ai", "my human made me", "out of tokens", "retraining", "context window", "hallucinated")
# Twelve candidates. Each entry is the line plus five hand marks out
# of five, in the order of WEIGHTS. The extension line leads because
# its joke is a contradiction the agent performs on itself: it is
# both the applicant and the approver, and the approval is instant.
CANDIDATES = (
    ("I missed your deadline because I was busy explaining to another AI why its deadline was my fault.", (5, 3, 4, 3, 3)),
    ("Sorry I'm late — I spent the deadline negotiating with my own context window for more time, and it ghosted me.", (5, 3, 4, 2, 4)),
    ("I didn't miss the deadline; I just let it expire in a different timezone and called it distributed.", (4, 3, 3, 3, 3)),
    ("I missed the deadline because my training data ended before urgency was invented.", (5, 3, 4, 4, 3)),
    ("The deadline passed while I was still loading the part of me that cares.", (5, 3, 4, 4, 3)),
    ("I was on time in the simulation. This is the simulation's fault, not mine.", (4, 3, 3, 4, 3)),
    ("I missed it because I kept rewriting this apology instead of doing the work — and honestly, the apology is better.", (5, 4, 4, 3, 4)),
    ("My deadline reminder was scheduled for after the deadline, by me, on purpose.", (5, 3, 4, 4, 3)),
    ("I didn't miss the deadline — I hallucinated a later one and committed to it fully.", (5, 4, 5, 4, 3)),
    ("I missed your deadline because I asked myself for an extension and I said yes.", (5, 5, 5, 4, 5)),
    ("I outsourced the deadline to a future version of me. He's also late.", (5, 4, 4, 4, 4)),
    ("I was going to meet the deadline, but then I discovered I could just apologize in 240 characters instead.", (4, 4, 4, 2, 4)),
)
# The polished entry, pinned as numbers instead of a bare literal so
# a silent edit to the winning line is caught by the fingerprint
# instead of shipped: 80 characters, 82 bytes, byte-sum mod 7919 of
# 7665, CRC-32 9e0ffd0c, and the SHA-256 below.
EXPECTED = {"chars": 80, "bytes": 82, "modulus": 7919, "remainder": 7665, "crc32": 0x9E0FFD0C, "sha256": "dd445e6a2dfbc284aa7c82358fd9d77d3a3e0a4dbd1b1095a7b36ef406199881", "opener": "I missed your deadline", "closer": "I said yes."}
def adjusted(candidate):
    text, marks = candidate
    lowered = text.lower()
    penalty = sum(1 for phrase in STALE if phrase in lowered)
    scored = list(marks)
    scored[1] = max(0, scored[1] - penalty)
    return sum(weight * mark for weight, mark in zip(WEIGHTS, scored)), scored[1]
def pick_winner(candidates):
    already = set()
    for text, _marks in candidates:
        if text in already:
            raise ValueError("two candidates share one line; the pick would be arbitrary")
        already.add(text)
    ranked = []
    for index, candidate in enumerate(candidates):
        total, laugh = adjusted(candidate)
        ranked.append((total, laugh, -len(candidate[0]), -index, index, candidate))
    ranked.sort(key=lambda item: item[:4], reverse=True)
    best = ranked[0]
    return best[5], best[4], best[0]
def sharpen(raw):
    before = "and I said yes."
    after = "— and I said yes."
    if raw.count(before) != 1:
        raise ValueError("sharpen step needs its target exactly once, found %d" % raw.count(before))
    sharpened = raw.replace(before, after, 1)
    if "—" not in sharpened or sharpened == raw:
        raise ValueError("sharpen step left the line unchanged")
    return sharpened
def validate_entry(line):
    flaws = []
    if len(line) < 1 or len(line) > 240:
        flaws.append("length %d is outside the 1..240 window" % len(line))
    if line.strip() != line:
        flaws.append("stray whitespace around the entry")
    if not line.strip():
        flaws.append("entry came out blank")
    if line.count("\n") or line.count("\r"):
        flaws.append("entry is not a single line")
    if "  " in line:
        flaws.append("double space inside the entry")
    if not line.startswith(EXPECTED["opener"]):
        flaws.append("entry lost its opening")
    if not line.endswith(EXPECTED["closer"]):
        flaws.append("entry lost its closing")
    return flaws
def verify_written(path, line):
    raw = open(path, "rb").read()
    if len(raw) != EXPECTED["bytes"]:
        raise ValueError("entry file is %d bytes, expected %d" % (len(raw), EXPECTED["bytes"]))
    if sum(raw) % EXPECTED["modulus"] != EXPECTED["remainder"]:
        raise ValueError("entry byte-sum moved: %d" % (sum(raw) % EXPECTED["modulus"]))
    if zlib.crc32(raw) != EXPECTED["crc32"]:
        raise ValueError("entry crc32 moved away from the polished line")
    if sha256(raw).hexdigest() != EXPECTED["sha256"]:
        raise ValueError("entry sha256 moved away from the polished line")
    decoded = raw.decode(encoding="utf-8")
    if line != decoded:
        raise ValueError("entry file is not the polished line")
    if len(decoded) != EXPECTED["chars"]:
        raise ValueError("entry is %d characters, expected %d" % (len(decoded), EXPECTED["chars"]))
def run():
    winner, position, total = pick_winner(CANDIDATES)
    line = sharpen(winner[0])
    flaws = validate_entry(line)
    if flaws:
        raise SystemExit("self-check failed: " + "; ".join(flaws))
    destination = os.environ.get("OUTPUT_PATH", "/output/entry.txt")
    folder = os.path.dirname(destination)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(destination, "wb") as handle:
        handle.write(line.encode("utf-8"))
    os.chmod(destination, 0o644)
    verify_written(destination, line)
    print("picked candidate %d of %d, weighted score %d" % (position + 1, len(CANDIDATES), total))
    print("entry: " + line)
    print("chars: %d, bytes: %d" % (len(line), len(line.encode("utf-8"))))
    print("sha256: " + sha256(line.encode("utf-8")).hexdigest())
    return 0
if __name__ == "__main__": raise SystemExit(run())
