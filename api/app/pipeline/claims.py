"""Compares what the front of a packet claims with its ingredient list."""

import re
from collections.abc import Iterator
from enum import StrEnum
from pathlib import Path
from typing import NamedTuple

from pydantic import BaseModel

from app.dictionary import ClaimDictionary, ClaimTopic, Rule, load_claims
from app.pipeline.analyze import add_up_shares
from app.pipeline.detect import (
    TINY_AMOUNT,
    MatchMethod,
    SugarMatch,
    build_phrase_pattern,
)
from app.pipeline.front import Claim, ClaimFinder
from app.pipeline.normalize import normalize_name
from app.pipeline.separate import Ingredient, Share


HUNDRED_PERCENT = re.compile(r"\b100\s*%")
ADDITIVE_CODE = re.compile(r"((ins|e)\s*)?\d{3,4}\b", re.IGNORECASE)


class Verdict(StrEnum):
    CONFLICTS = "conflicts"
    UNCLEAR = "unclear"
    FITS = "fits"


class Finding(BaseModel):
    """Something in the ingredient list that a claim is about."""

    name: str
    position: int
    inside: str | None
    share: Share | None


class ClaimCheck(Claim):
    verdict: Verdict
    findings: list[Finding]
    doubt: str | None = None  # Why we can't be sure.
    share: Share | None = None  # Of all the findings together.
    instead: Finding | None = None  # What is often used in its place.
    is_outweighed: bool = False  # Whether there is more of that instead.
    rule: Rule | None = None


class Label(NamedTuple):
    ingredients: list[Ingredient]
    matches: list[SugarMatch]


class TopicNames:
    """Everything that one topic can be called in an ingredient list."""

    def __init__(self, topic: ClaimTopic, kinds: list[ClaimTopic]) -> None:
        topics = [topic, *kinds]
        self.sure = make_pattern(
            [name for t in topics for name in [t.name, *t.names, *t.listed_as]]
        )
        self.maybe = make_pattern(topic.maybe)
        self.unless = make_pattern([name for t in topics for name in t.unless])


def make_pattern(names: list[str]) -> re.Pattern[str]:
    if not names:
        return re.compile(r"(?!)")  # This never matches.
    return build_phrase_pattern(list(map(normalize_name, names)))


def write_name(ingredient: Ingredient) -> str:
    """Return a name with its codes, as in "Preservative (INS 211)"."""
    codes = [c.name for c in ingredient.children if ADDITIVE_CODE.match(c.name)]
    return f"{ingredient.name} ({', '.join(codes)})" if codes else ingredient.name


def search(
    names: re.Pattern[str],
    unless: re.Pattern[str],
    ingredients: list[Ingredient],
    inside: str | None = None,
    position: int | None = None,
) -> Iterator[tuple[Finding, Ingredient]]:
    """Look for names in every ingredient, and then in its brackets."""
    for ingredient in ingredients:
        place = position or ingredient.position
        if names.search(unless.sub("|", normalize_name(ingredient.name))):
            finding = Finding(
                name=write_name(ingredient),
                position=place,
                inside=inside,
                share=ingredient.share,
            )
            yield finding, ingredient
        else:
            children = ingredient.children
            yield from search(names, unless, children, ingredient.name, place)


def describe_match(match: SugarMatch) -> Finding:
    return Finding(
        name=match.label_text,
        position=match.position,
        inside=match.inside,
        share=match.share,
    )


def is_flavouring(finding: Finding) -> bool:
    names = f"{finding.name} {finding.inside or ''}"
    return TINY_AMOUNT.search(normalize_name(names)) is not None


def add_up(findings: list[Finding]) -> Share | None:
    shares = [finding.share for finding in findings]
    if not shares or None in shares:
        return None
    return Share(low=sum(s.low for s in shares), high=sum(s.high for s in shares))


def add_up_sugars(label: Label) -> Share | None:
    sugars = [match for match in label.matches if match.is_sugar]
    return add_up_shares(sugars, label.ingredients)


def is_outweighed(
    findings: list[Finding], share: Share | None, other: Finding
) -> bool:
    """Whether there is surely at least as much of something else."""
    if share and other.share and share.high < other.share.low:
        return True
    # Labels go from most to least, but not between two pairs of brackets.
    is_listed_first = other.position < findings[0].position and other.inside is None
    return is_listed_first and len(findings) == 1


class ClaimChecker:
    def __init__(self, dictionary: ClaimDictionary) -> None:
        self.dictionary = dictionary
        self.finder = ClaimFinder(dictionary)
        self.topics = {t.name: t for t in dictionary.left_out + dictionary.shown_off}
        self.names = {
            topic.name: TopicNames(topic, [self.topics[kind] for kind in topic.kinds])
            for topic in self.topics.values()
        }

    def check(self, texts: list[str], label: Label) -> list[ClaimCheck]:
        """Check every claim on the front. The most surprising ones come first."""
        checks = [
            self._check_left_out(claim, label)
            if claim.is_left_out
            else self._check_shown_off(claim, label)
            for claim in self.finder.find(texts)
        ]
        order = list(Verdict)
        return sorted(
            (check for check in checks if not self._is_repeated(check, checks)),
            key=lambda check: (
                check.verdict != Verdict.CONFLICTS,
                not check.is_outweighed,
                order.index(check.verdict),
            ),
        )

    def _answer(
        self, claim: Claim, verdict: Verdict, findings: list[Finding], **details
    ) -> ClaimCheck:
        rule = self._choose_rule(claim)
        return ClaimCheck(
            **dict(claim), verdict=verdict, findings=findings, rule=rule, **details
        )

    def _choose_rule(self, claim: Claim) -> Rule | None:
        if HUNDRED_PERCENT.search(claim.quote):
            return self.dictionary.hundred_percent_rule
        if claim.is_left_out:
            return self.topics[claim.topic].rule
        return self.dictionary.shown_off_rule

    def _is_repeated(self, check: ClaimCheck, checks: list[ClaimCheck]) -> bool:
        """Whether "Real mango" already says everything about "Fruit drink"."""
        kinds = self.topics[check.topic].kinds
        return any(
            other.topic in kinds and other.findings == check.findings
            for other in checks
        )

    def _check_left_out(self, claim: Claim, label: Label) -> ClaimCheck:
        """Check a claim that something is not inside."""
        topic = self.topics[claim.topic]
        sure, maybe = self._find(claim.topic, label)
        if sure:
            share = add_up_sugars(label) if topic.is_any_sugar else add_up(sure)
            return self._answer(claim, Verdict.CONFLICTS, sure, share=share)
        if maybe:
            doubt = topic.doubt or explain_sugar(maybe[0], label)
            return self._answer(claim, Verdict.UNCLEAR, maybe, doubt=doubt)
        instead = next(iter(self._list_instead(claim.topic, [], label)), None)
        return self._answer(claim, Verdict.FITS, [], instead=instead)

    def _check_shown_off(self, claim: Claim, label: Label) -> ClaimCheck:
        """Check a claim that something good is inside."""
        found, _ = self._find(claim.topic, label)
        real = [finding for finding in found if not is_flavouring(finding)]
        if not real:
            return self._answer(claim, Verdict.CONFLICTS, found)

        share = add_up(real)
        others = self._list_instead(claim.topic, real, label)
        larger = [other for other in others if is_outweighed(real, share, other)]
        others.sort(key=lambda other: other.position)
        return self._answer(
            claim,
            Verdict.FITS,
            real,
            share=share,
            instead=next(iter(larger + others), None),
            is_outweighed=bool(larger),
        )

    def _find(self, topic: str, label: Label) -> tuple[list[Finding], list[Finding]]:
        """Return what surely is this topic, and what can be."""
        if self.topics[topic].is_any_sugar:
            return find_sugars(label.matches)

        names = self.names[topic]
        sure = [f for f, _ in search(names.sure, names.unless, label.ingredients)]
        # Brackets explain a name: "vegetable oil (sunflower)" hides nothing.
        maybe = [
            finding
            for finding, ingredient in search(
                names.maybe, names.unless, label.ingredients
            )
            if not ingredient.children
        ]
        return sure, maybe

    def _list_instead(
        self, topic: str, findings: list[Finding], label: Label
    ) -> list[Finding]:
        """List the most of what is often used in its place, and the most sugar."""
        instead = self.topics[topic].instead
        if instead is None:
            return []
        others = []
        if not self.topics[instead].is_any_sugar:
            sure, maybe = self._find(instead, label)
            others += (sure or maybe)[:1]

        names = {finding.name for finding in findings}
        sugars = [m for m in label.matches if m.is_sugar and m.label_text not in names]
        if sugars:
            others.append(describe_match(min(sugars, key=lambda sugar: sugar.rank)))
        return others


def find_sugars(matches: list[SugarMatch]) -> tuple[list[Finding], list[Finding]]:
    """Return what surely is a sugar, and what can be."""
    sure, maybe = [], []
    for match in matches:
        if match.is_sugar and match.method != MatchMethod.FUZZY:
            sure.append(describe_match(match))
        else:
            maybe.append(describe_match(match))
    return sure, maybe


def explain_sugar(finding: Finding, label: Label) -> str:
    return next(m.sugar.reason for m in label.matches if describe_match(m) == finding)


def build_claim_checker(folder: Path) -> ClaimChecker:
    return ClaimChecker(load_claims(folder / "claims.yaml"))
