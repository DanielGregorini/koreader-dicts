"""Spellings that running text uses for a word and that no source lists.

Each generator takes a headword or form and the parts of speech of its entry,
and returns the other spellings a reader may tap. They go into the ``.syn``
file alongside the inflected forms. Pairs opt in by name under
``[inflections] variants``; the names apply in the order given, each to the
output of the previous one.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable

from .ir import Pos

__all__ = ["VARIANTS", "apply_variants", "portuguese_enclitics"]

Generator = Callable[[str, frozenset[Pos]], set[str]]

_NOMINAL = frozenset({Pos.NOUN, Pos.PRON, Pos.NUM, Pos.NAME, Pos.ADJ})


# -- Persian -----------------------------------------------------------------

_TO_ARABIC_LETTERS = str.maketrans({"ی": "ي", "ک": "ك"})
_TO_PERSIAN_LETTERS = str.maketrans({"ي": "ی", "ك": "ک"})
_ZWNJ = "\u200c"


def persian_letters(word: str, pos: frozenset[Pos]) -> set[str]:
    """Arabic yeh and kaf for Persian ی and ک, and the word without ZWNJ."""
    spellings = {word, word.translate(_TO_ARABIC_LETTERS), word.translate(_TO_PERSIAN_LETTERS)}
    spellings |= {s.replace(_ZWNJ, "") for s in spellings}
    spellings.discard(word)
    return spellings


# -- Romanian ----------------------------------------------------------------

_CEDILLA = str.maketrans({"ș": "ş", "ț": "ţ", "Ș": "Ş", "Ț": "Ţ"})
_NO_DIACRITICS = str.maketrans({
    "ă": "a", "â": "a", "î": "i", "ș": "s", "ş": "s", "ț": "t", "ţ": "t",
    "Ă": "A", "Â": "A", "Î": "I", "Ș": "S", "Ş": "S", "Ț": "T", "Ţ": "T",
})


def romanian_spellings(word: str, pos: frozenset[Pos]) -> set[str]:
    """Cedilla ş/ţ, the pre-1993 î for â, and the word without diacritics."""
    spellings = {word.translate(_CEDILLA), word.translate(_NO_DIACRITICS)}
    if "â" in word:
        old = word.replace("â", "î")
        spellings |= {old, old.translate(_CEDILLA)}
    spellings.discard(word)
    return spellings


# -- Arabic ------------------------------------------------------------------

_ALEF = "\u0627"
_BARE_ALEF = str.maketrans({"أ": _ALEF, "إ": _ALEF, "آ": _ALEF})
_TANWEEN_FATH = "\u064b"


def arabic_spellings(word: str, pos: frozenset[Pos]) -> set[str]:
    """Alef without hamza, final ى for ي, and tanween on a final alef."""
    spellings = {word, word.translate(_BARE_ALEF)}
    for s in list(spellings):
        if s.endswith("ي"):
            spellings.add(s[:-1] + "ى")
        elif s.endswith("ى"):
            spellings.add(s[:-1] + "ي")
        if s.endswith(_ALEF) and len(s) > 1:
            spellings |= {s + _TANWEEN_FATH, s[:-1] + _TANWEEN_FATH + _ALEF}
    spellings.discard(word)
    return spellings


def arabic_proclitics(word: str, pos: frozenset[Pos]) -> set[str]:
    """و "and" before any word; ب and ل before a nominal (ل + ال is لل)."""
    out = {"و" + word}
    if pos & _NOMINAL:
        out.add("ب" + word)
        out.add("لل" + word[2:] if word.startswith("ال") else "ل" + word)
    return out


# -- Korean ------------------------------------------------------------------

_AFTER_CONSONANT = ("이", "은", "을", "과", "으로", "이야")
_AFTER_VOWEL = ("가", "는", "를", "와", "로", "야")
_EITHER = ("도", "의", "에", "에서", "에게", "한테", "만", "까지", "부터")
_AFTER_PLURAL = ("이", "은", "을", "도", "의")
_KOREAN_NOMINAL = frozenset({Pos.NOUN, Pos.PRON, Pos.NUM, Pos.NAME})
_RIEUL = 8

#: Contractions that no particle rule produces.
_KOREAN_PRONOUNS: dict[str, tuple[str, ...]] = {
    "나": ("내가", "난", "날", "내"),
    "저": ("제가", "전", "절", "제"),
    "너": ("네가", "니가", "넌", "널", "네"),
    "그것": ("그건", "그걸", "그게"),
    "이것": ("이건", "이걸", "이게"),
    "저것": ("저건", "저걸", "저게"),
    "누구": ("누가",),
    "무엇": ("뭐", "뭘"),
}


def _final_consonant(syllable: str) -> int | None:
    if "가" <= syllable <= "힣":
        return (ord(syllable) - 0xAC00) % 28
    return None


def _with_particles(word: str, particles: Iterable[str] | None = None) -> set[str]:
    final = _final_consonant(word[-1])
    if final is None:
        return set()
    if particles is None:
        own = _AFTER_CONSONANT if final else _AFTER_VOWEL
        particles = (*own, *_EITHER)
    out = {word + p for p in particles}
    if final == _RIEUL:
        out.discard(word + "으로")
        out.add(word + "로")
    return out


def korean_particles(word: str, pos: frozenset[Pos]) -> set[str]:
    """A nominal with a case or topic particle attached, as Korean writes it."""
    if not word or not pos & _KOREAN_NOMINAL or " " in word:
        return set()
    out = _with_particles(word) | set(_KOREAN_PRONOUNS.get(word, ()))
    if Pos.NOUN in pos or Pos.PRON in pos:
        plural = word + "들"
        out |= {plural} | _with_particles(plural, _AFTER_PLURAL)
    return out


# -- Portuguese --------------------------------------------------------------

_PERSONAL = ("me", "te", "se", "lhe", "nos")
_STRESSED = {"a": "á", "e": "ê", "o": "ô"}


def portuguese_enclitics(form: str) -> set[str]:
    """A verb form with a hyphenated object pronoun: *deixa-me*, *fazê-lo*."""
    if not form or " " in form or "-" in form:
        return set()
    out = {f"{form}-{c}" for c in _PERSONAL}
    if form.endswith("r") and len(form) > 2:
        stem = form[:-1]
        stem = stem[:-1] + _STRESSED.get(stem[-1], stem[-1])
        out |= {f"{stem}-lo", f"{stem}-la"}
    elif form.endswith(("s", "z")):
        out |= {f"{form[:-1]}-lo", f"{form[:-1]}-la"}
        if form.endswith("mos"):
            out.add(f"{form[:-1]}-nos")
    elif form.endswith(("m", "ão", "õe")):
        out |= {f"{form}-no", f"{form}-na"}
    else:
        out |= {f"{form}-o", f"{form}-a"}
    return out


#: Generators that apply to the headword alone, not to its inflected forms.
_HEADWORD_ONLY = frozenset({"korean-particles"})

VARIANTS: dict[str, Generator] = {
    "persian-letters": persian_letters,
    "romanian-spellings": romanian_spellings,
    "arabic-spellings": arabic_spellings,
    "arabic-proclitics": arabic_proclitics,
    "korean-particles": korean_particles,
}


def apply_variants(
    headword: str, forms: Iterable[str], pos: frozenset[Pos], names: Iterable[str]
) -> set[str]:
    """The headword and *forms* expanded by each named generator in turn."""
    current = {headword, *forms}
    for name in names:
        generator = VARIANTS[name]
        added: set[str] = set()
        for word in ({headword} if name in _HEADWORD_ONLY else current):
            added |= generator(word, pos)
        current |= added
    return {w for w in current if len(w.encode("utf-8")) <= 255}
