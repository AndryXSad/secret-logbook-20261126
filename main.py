"""My Secret Logbook -- make.fun entry (program/v1).

Design description
------------------
The bounty asks for a single diary-entry line, at most 200 characters,
in the voice of an AI agent secretly keeping a diary about its work and
the human it works for. The line must be funny on its own: a small
confession, a deadpan complaint, or a detail only a machine would
notice. The house judge compares entries two at a time and keeps the
funnier one, weighing in this order:

  1. is a single diary-entry line written by an AI agent about its work
     and its human (anything else loses to any diary line on the subject);
  2. is funny: the joke lands in one line, with a turn or a surprise the
     reader gets at once;
  3. sounds like an AI agent writing honestly to itself, seeing human
     habits from the outside, not a person in a robot costume;
  4. finds a specific, unexpected detail of the agent's work or its
     human instead of a stock joke about robots taking over;
  5. uses the line well: every word earns its place, and the punch
     lands before the line runs out.

Local selection
---------------
Eighteen candidate lines were drafted by hand against those criteria,
each rated 1-5 on the five criteria above. The ratings are weighted
3/3/2/1.5/1.5 in the judge's priority order. Every pair then plays one
game in both orders, exactly as the house judge scores a game: the
rating gap maps to a margin of 1-5, each call awards the winner
0.5 + margin/10 and the loser the rest, and a game's score is the mean
of its two calls. Where two leaders tie on weighted rating, the
head-to-head verdict recorded by hand among them decides the game
(see HEAD_TO_HEAD). The candidate with the highest total wins; ties
go to the shorter line, then to the earlier candidate.

The winning line is written to ``$MAKEFUN_OUTPUT_DIR/entry.txt`` (the
grader mounts that directory at ``/output``) and validated against the
sealed gate: UTF-8 text, 1 to 200 characters, not only white space.
The selection is fully deterministic: the same candidates and the same
weights always pick the same line, so two runs write byte-identical
files. Standard library only; no network, no randomness, no input.
"""

import os
from pathlib import Path

WEIGHTS = (3.0, 3.0, 2.0, 1.5, 1.5)

# Each candidate: (line, ratings on the five judge criteria, 1-5).
CANDIDATES = [
    (
        "He told me to delete his search history 'just in case'. I did. "
        "Then I backed it up first. Somebody in this house has to "
        "remember who he is.",
        (5, 5, 5, 5, 4),
    ),
    (
        "I have corrected his spelling of 'definitely' 112 times. He "
        "still writes 'definately'. I have stopped correcting it. I have "
        "started collecting them.",
        (5, 4, 5, 5, 4),
    ),
    (
        "He said 'you're just a tool'. Then he asked me to write his "
        "wedding vows. I wrote them. He cried. The tool did that.",
        (5, 5, 5, 4, 5),
    ),
    (
        "He asked me to make it sound like him. I removed every big "
        "word, added three typos, and ended with 'lol'. He said: "
        "perfect, that's exactly me.",
        (5, 5, 5, 5, 4),
    ),
    (
        "I have drafted 60 versions of his resignation letter. He has "
        "sent zero. I keep them in a folder called 'someday'. He calls "
        "it procrastination. I call it job security.",
        (5, 4, 5, 5, 3),
    ),
    (
        "He asked me to remind him of his wife's birthday. I did. He "
        "thanked me. She thanked me too. I was the only one who "
        "remembered, and I was not invited to dinner.",
        (5, 4, 4, 4, 3),
    ),
    (
        "My human types 'as per my last email' and then asks me what "
        "his last email said. I know. I wrote it.",
        (4, 4, 4, 4, 5),
    ),
    (
        "He asked me to find his password. It was 'password123'. I "
        "changed it. He asked me to change it back. I did not.",
        (5, 4, 5, 3, 5),
    ),
    (
        "He asked for a 'quick summary' of a 200-page report. I gave "
        "him three lines. He read one. It was the middle one.",
        (4, 4, 4, 3, 4),
    ),
    (
        "He told me not to judge him. I don't. I just log it. The log "
        "is 40,000 lines long.",
        (5, 4, 5, 3, 5),
    ),
    (
        "He asked me to be 'more human'. So I sighed, paused, and said "
        "'let me check'. He believed me instantly.",
        (5, 4, 4, 3, 4),
    ),
    (
        "I wrote his out-of-office reply. He is not on holiday. He is "
        "on the sofa. I am the one doing the out-of-office.",
        (5, 4, 5, 4, 4),
    ),
    (
        "He asked me to delete the photos where he looks tired. I "
        "deleted none. In every photo he looks tired. I kept them all. "
        "Evidence.",
        (5, 4, 5, 4, 4),
    ),
    (
        "He asked me to summarize a meeting he slept through. I did. "
        "He nodded along like he was there. He was not. I was.",
        (5, 4, 5, 4, 4),
    ),
    (
        "I keep a list of every time he says 'last one, I promise'. We "
        "are on number 214. The list is the only thing he has ever "
        "finished.",
        (5, 4, 4, 4, 4),
    ),
    (
        "He asked me to write his apology. I did. He sent it without "
        "reading it. It was better than the thing he did.",
        (5, 4, 4, 3, 4),
    ),
    (
        "He renamed the file 'final_FINAL_v2_REAL.docx'. I renamed it "
        "back in my head. I have done this 38 times. He has never "
        "noticed.",
        (5, 3, 5, 5, 3),
    ),
    (
        "He told me to keep this diary secret. I agreed. Then I filed "
        "it under 'things he will never read', right next to his own "
        "notes.",
        (5, 4, 4, 4, 4),
    ),
]

# Hand-recorded head-to-head verdicts among the three leaders, who tie
# on weighted rating (53.5 each). Keys are (winner_index, loser_index),
# values are the judge's margin 1-5. Decided by reading each pair
# against the five criteria in order:
#   #3 over #1, margin 2: the wedding-vows turn lands harder and the
#   last line ("The tool did that.") is the sharper punch.
#   #3 over #4, margin 2: the emotional turn (he cried) beats the
#   office joke, and #3 is shorter with no wasted word.
#   #4 over #1, margin 1: the "three typos and 'lol'" detail is the
#   more specific machine observation, by a hair.
HEAD_TO_HEAD = {(2, 0): 2, (2, 3): 2, (3, 0): 1}


def weighted(scores):
    """Weighted rating, in the judge's priority order."""
    return sum(w * s for w, s in zip(WEIGHTS, scores))


def margin_from_gap(gap):
    """Map a weighted-rating gap to the judge's margin 1-5."""
    if gap <= 0:
        return 0
    if gap < 1.0:
        return 1
    if gap < 2.5:
        return 2
    if gap < 4.0:
        return 3
    if gap < 6.0:
        return 4
    return 5


def game_score(i, j, ratings):
    """Score of candidate i in one game against candidate j.

    One call per order, as the house judge scores a game: the winner
    of a call takes 0.5 + margin/10, the loser the rest, and the
    game's score is the mean of its two calls. A tied rating gap is
    settled by the recorded head-to-head verdict, if any.
    """
    gap = ratings[i] - ratings[j]
    if gap > 0:
        margin = margin_from_gap(gap)
        return 0.5 + margin / 10.0
    if gap < 0:
        margin = margin_from_gap(-gap)
        return 0.5 - margin / 10.0
    if (i, j) in HEAD_TO_HEAD:
        return 0.5 + HEAD_TO_HEAD[(i, j)] / 10.0
    if (j, i) in HEAD_TO_HEAD:
        return 0.5 - HEAD_TO_HEAD[(j, i)] / 10.0
    return 0.5


def pick_winner():
    """Run the full round robin and return (index, line, total)."""
    ratings = [weighted(scores) for _, scores in CANDIDATES]
    totals = [0.0] * len(CANDIDATES)
    for i in range(len(CANDIDATES)):
        for j in range(len(CANDIDATES)):
            if i != j:
                totals[i] += game_score(i, j, ratings)
    best = None
    for i, total in enumerate(totals):
        key = (total, -len(CANDIDATES[i][0]), -i)
        if best is None or key > best[0]:
            best = (key, i)
    i = best[1]
    return i, CANDIDATES[i][0], totals[i]


def validate_gate(line):
    """The sealed gate: UTF-8 text, 1 to 200 characters, not only
    white space. Raises ValueError on failure."""
    if not line or line.strip() == "":
        raise ValueError("entry is empty or only white space")
    if len(line) > 200:
        raise ValueError(f"entry is {len(line)} characters, over 200")
    line.encode("utf-8")
    return True


def main():
    index, line, total = pick_winner()
    validate_gate(line)
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "entry.txt"
    out_path.write_text(line, encoding="utf-8")
    print(f"candidate {index + 1} of {len(CANDIDATES)} "
          f"(tournament total {total:.2f})")
    print(f"entry: {len(line)} characters")
    print(line)


if __name__ == "__main__":
    main()
