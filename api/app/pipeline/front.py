"""Finds the claims on the front of a packet, such as "No added sugar"."""

import re

from pydantic import BaseModel

from app.dictionary import ClaimDictionary
from app.pipeline.normalize import normalize_name

MAX_QUOTE = 45  # Longer quotes are several sentences that ran together.
MAX_WORDS_BETWEEN = 4  # As in "no added colours, flavours or preservatives".

BROKEN_WORD = re.compile(r"(?<=\w)-\n(?=\w)")
NUMBER_ONE = re.compile(r"\bno[. ]*1\b", re.IGNORECASE)  # "India's No. 1 honey"
SENTENCE_END = re.compile(r"[.!|•*]+(\s+|$)")
FREE_FROM = re.compile(r"\bfree (from|of)\b")
WORD = re.compile(r"\w")

# In capital letters, l and 1 look like I. We write all three the same way.
LOOKALIKES = str.maketrans("l1", "ii")


class Claim(BaseModel):
    """Something that the front of a packet says about one topic."""

    topic: str
    quote: str
    is_left_out: bool  # "No palm oil" instead of "With real honey".


def simplify(text: str) -> str:
    """Return a simple form of some text, used only for comparing."""
    simple = NUMBER_ONE.sub("", normalize_name(text))
    return FREE_FROM.sub("no", simple).translate(LOOKALIKES)


def simplify_all(words: str) -> set[str]:
    return {simplify(word) for word in words.split()}


NO_WORDS = simplify_all("no zero 0 0g nil without never noadded")
YES_WORDS = simplify_all("with made real only but rich high source contains 100")
UNFINISHED = NO_WORDS | simplify_all("added made with real of the from or and")
FREE_AFTER = re.compile(r"\s*free\b")
TASTE_AFTER = re.compile(rf"\s+({simplify('flavour')}|{simplify('flavor')})")


def rank_quote(claim: Claim) -> tuple[bool, int]:
    """Prefer "Made with real honey" to "Honey", and to "Our honey farmers"."""
    words = set(simplify(claim.quote).split())
    return bool(words & YES_WORDS), len(claim.quote)


def split_lines(text: str) -> list[str]:
    """Return one line for each sentence, and leave out lines without words."""
    text = NUMBER_ONE.sub("No.1", BROKEN_WORD.sub("", text))
    lines = SENTENCE_END.sub("\n", text).splitlines()
    return [line.strip(" ,;:-–") for line in lines if WORD.search(line)]


def means_no(before: str, meant_no: bool) -> bool:
    """Whether the words before a topic, or an earlier "no", leave it out."""
    words = before.split()
    if "\n" in before or len(words) > MAX_WORDS_BETWEEN:
        meant_no = False  # A new line is a new claim.
    for word in words[-MAX_WORDS_BETWEEN:]:  # The last one decides.
        if word in NO_WORDS:
            meant_no = True
        elif word in YES_WORDS:
            meant_no = False
    return meant_no


class ClaimFinder:
    def __init__(self, dictionary: ClaimDictionary) -> None:
        self.left_out = {topic.name for topic in dictionary.left_out}
        self.topics = {
            simplify(name): topic.name
            for topic in dictionary.left_out + dictionary.shown_off
            for name in [topic.name, *topic.names]
        }
        # Photos often lose the spaces: "NOMAIDA", "ZERO PALMOIL", "SUGARFREE".
        self.glued = {name.replace(" ", ""): t for name, t in self.topics.items()}
        longest_first = sorted(self.topics, key=len, reverse=True)
        options = "|".join(name.replace(" ", r"\s*") for name in longest_first)
        self.pattern = re.compile(rf"\b(no|zero|0)?({options})(?=free\b|\b)")

    def find(self, texts: list[str]) -> list[Claim]:
        """Return one claim for every topic, with the quote that says the most."""
        claims: dict[str, Claim] = {}
        for claim in (claim for text in texts for claim in self._find_in(text)):
            known = claims.get(claim.topic)
            if known is None or rank_quote(claim) > rank_quote(known):
                claims[claim.topic] = claim
        return list(claims.values())

    def _find_in(self, text: str) -> list[Claim]:
        """Find the topics in one piece of text, and what it says about them."""
        lines = split_lines(text)
        simple_lines = list(map(simplify, lines))
        simple = "\n".join(simple_lines)

        claims = []
        is_no = False
        end = 0
        for match in self.pattern.finditer(simple):
            before = simple[end : match.start(2)]
            is_no = means_no(before, is_no)
            end = match.end()
            if TASTE_AFTER.match(simple, end):
                continue  # "Mango flavour" doesn't say that there is mango in it.
            free = FREE_AFTER.match(simple, end)
            end = free.end() if free else end

            name = " ".join(match.group(2).split())
            topic = self.glued[name.replace(" ", "")]
            is_left_out = topic in self.left_out
            if is_left_out != (is_no or free is not None):
                continue  # Nobody boasts about palm oil, or about "no honey".

            first = simple.count("\n", 0, match.start())
            while first > 0 and simple_lines[first - 1].split()[-1] in UNFINISHED:
                first -= 1  # The quote starts on an earlier line.
            last = simple.count("\n", 0, end)
            quote = " ".join(lines[first : last + 1])
            is_glued = match.group(1) or "noadded" in before or name not in self.topics
            is_used = any(claim.quote == quote for claim in claims)
            if is_glued or is_used or len(quote) > MAX_QUOTE:
                quote = f"No {topic}" if is_left_out else topic
            claims.append(Claim(topic=topic, quote=quote, is_left_out=is_left_out))
        return claims
