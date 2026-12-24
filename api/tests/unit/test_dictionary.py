from pathlib import Path

import pytest
from pydantic import ValidationError

from app.dictionary import (
    Category,
    load_allergens,
    load_claims,
    load_dictionary,
    load_guards,
)

PROJECT_ROOT = Path(__file__).parents[3]

ENTRY = """
  - name: {name}
    synonyms: [{synonym}]
    category: {category}
    reason: Test reason
    source: Test source
"""


def write_yaml(folder: Path, *entries: str) -> Path:
    path = folder / "sugars.yaml"
    path.write_text('version: "test"\nsugars:' + "".join(entries), encoding="utf-8")
    return path


def test_real_dictionary_loads():
    dictionary = load_dictionary(PROJECT_ROOT / "dictionary" / "sugars.yaml")

    categories = {entry.name: entry.category for entry in dictionary.sugars}
    assert categories["jaggery"] == Category.ADDED_SUGAR


def test_misspelled_category_is_rejected(tmp_path):
    path = write_yaml(
        tmp_path, ENTRY.format(name="dextrose", synonym="glucose", category="aded_sugar")
    )

    with pytest.raises(ValidationError, match="category"):
        load_dictionary(path)


def test_same_name_in_two_entries_is_rejected(tmp_path):
    path = write_yaml(
        tmp_path,
        ENTRY.format(name="jaggery", synonym="gur", category="added_sugar"),
        ENTRY.format(name="cane sugar", synonym="Gur", category="added_sugar"),
    )

    with pytest.raises(ValidationError, match="listed under both"):
        load_dictionary(path)


def test_missing_file_is_reported(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_dictionary(tmp_path / "missing.yaml")


def test_names_that_differ_only_in_punctuation_are_rejected(tmp_path):
    path = write_yaml(
        tmp_path,
        ENTRY.format(name="maltodextrin", synonym="malto dextrin", category="ambiguous"),
        ENTRY.format(name="dextrin", synonym="Malto-Dextrin", category="ambiguous"),
    )

    with pytest.raises(ValidationError, match="listed under both"):
        load_dictionary(path)


def test_real_guards_load():
    guards = load_guards(PROJECT_ROOT / "dictionary" / "guards.yaml")

    assert "sugar free" in guards.phrases


def test_empty_guard_list_is_rejected(tmp_path):
    path = tmp_path / "guards.yaml"
    path.write_text("phrases: []", encoding="utf-8")

    with pytest.raises(ValidationError, match="phrases"):
        load_guards(path)


def write_claims(folder: Path, topic: str) -> Path:
    path = folder / "claims.yaml"
    rule = "{text: Print how much., source: a link}"
    lines = [
        'version: "test"',
        f"shown_off_rule: {rule}",
        f"hundred_percent_rule: {rule}",
        "left_out: [{name: maida}]",
        f"shown_off: [{topic}]",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def test_real_claims_load():
    claims = load_claims(PROJECT_ROOT / "dictionary" / "claims.yaml")

    assert "palm oil" in [topic.name for topic in claims.left_out]
    assert "honey" in [topic.name for topic in claims.shown_off]


def test_claims_with_a_repeated_name_are_rejected(tmp_path):
    path = write_claims(tmp_path, "{name: flour, names: [Maida]}")

    with pytest.raises(ValidationError, match="listed twice"):
        load_claims(path)


def test_claims_with_an_unknown_topic_are_rejected(tmp_path):
    path = write_claims(tmp_path, "{name: oats, instead: mayda}")

    with pytest.raises(ValidationError, match="unknown topics"):
        load_claims(path)


def test_doubtful_names_need_a_reason(tmp_path):
    path = write_claims(tmp_path, "{name: ghee, maybe: [vegetable fat]}")

    with pytest.raises(ValidationError, match="can be in doubt"):
        load_claims(path)


def test_real_allergens_load():
    dictionary = load_allergens(PROJECT_ROOT / "dictionary" / "allergens.yaml")

    assert "gluten" in [entry.name for entry in dictionary.allergens]


def test_precise_allergens_come_before_general_ones(tmp_path):
    path = tmp_path / "allergens.yaml"
    path.write_text(
        'version: "test"\nallergens: [{name: nuts, kinds: [almonds]}, {name: almonds}]',
        encoding="utf-8",
    )

    with pytest.raises(ValidationError, match="before its kinds"):
        load_allergens(path)
