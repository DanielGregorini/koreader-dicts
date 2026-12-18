"""Spelling variants and clitic forms added to the inflection index."""

from __future__ import annotations

import pytest
from kdicts.ir import Pos
from kdicts.variants import VARIANTS, apply_variants, portuguese_enclitics

NOUN = frozenset({Pos.NOUN})
VERB = frozenset({Pos.VERB})


def test_persian_letters_cover_arabic_yeh_and_kaf_and_zwnj():
    out = VARIANTS["persian-letters"]("می\u200cکنم", VERB)
    assert "مي\u200cكنم" in out
    assert "میکنم" in out
    assert "ميكنم" in out
    assert "می\u200cکنم" not in out


def test_romanian_spellings():
    out = VARIANTS["romanian-spellings"]("mulțumesc", VERB)
    assert out >= {"mulţumesc", "multumesc"}
    assert VARIANTS["romanian-spellings"]("când", frozenset()) >= {"cînd", "cand"}


def test_arabic_spellings():
    spell = VARIANTS["arabic-spellings"]
    assert "انت" in spell("أنت", frozenset({Pos.PRON}))
    assert "فى" in spell("في", frozenset({Pos.PREP}))
    assert {"جدا\u064b", "جد\u064bا"} <= spell("جدا", frozenset({Pos.ADV}))


def test_arabic_proclitics_only_put_prepositions_on_nominals():
    clitic = VARIANTS["arabic-proclitics"]
    assert clitic("الكتاب", NOUN) == {"والكتاب", "بالكتاب", "للكتاب"}
    assert clitic("ذهب", VERB) == {"وذهب"}


@pytest.mark.parametrize(
    ("word", "expected", "absent"),
    [
        ("사람", {"사람이", "사람은", "사람을", "사람도", "사람들이", "사람으로", "사람이야"}, {"사람가", "사람는"}),
        ("우리", {"우리가", "우리는", "우리를", "우리로"}, {"우리이", "우리은"}),
        ("서울", {"서울로", "서울에서"}, {"서울으로"}),
    ],
)
def test_korean_particles_follow_the_final_consonant(word, expected, absent):
    out = VARIANTS["korean-particles"](word, NOUN)
    assert expected <= out
    assert not absent & out


def test_korean_pronoun_contractions():
    out = VARIANTS["korean-particles"]("저", frozenset({Pos.PRON}))
    assert {"제가", "저는", "전"} <= out
    assert "그건" in VARIANTS["korean-particles"]("그것", frozenset({Pos.PRON}))


def test_korean_particles_skip_verbs():
    assert VARIANTS["korean-particles"]("가다", VERB) == set()


@pytest.mark.parametrize(
    ("form", "expected"),
    [
        ("deixa", {"deixa-me", "deixa-o"}),
        ("fazer", {"fazer-me", "fazê-lo"}),
        ("matar", {"matá-lo"}),
        ("diz", {"diz-me", "di-lo"}),
        ("vemos", {"vemo-nos"}),
        ("fazem", {"fazem-no"}),
    ],
)
def test_portuguese_enclitics(form, expected):
    assert expected <= portuguese_enclitics(form)


def test_apply_variants_chains_in_order_and_keeps_the_input():
    out = apply_variants("أنا", (), frozenset({Pos.PRON}), ["arabic-spellings", "arabic-proclitics"])
    assert {"أنا", "انا", "وانا", "وأنا"} <= out


def test_korean_particles_attach_to_the_headword_only():
    out = apply_variants("사람", {"사람들"}, NOUN, ["korean-particles"])
    assert "사람이" in out
    assert "사람들들" not in out
