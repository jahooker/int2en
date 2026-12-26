"""Japanese numeral conversion, realisation and command-line behaviour."""

import itertools
import random
import subprocess
import sys
import unittest
from pathlib import Path

from numerals.japanese import Writer, analyse_all, spell
from numerals.japanese.realisation import (
    LIMIT,
    CounterPhrase,
    Lexeme,
    NegativePhrase,
    NumeralPhrase,
    Place,
    _boundary,
    _surface,
    analyse,
    compose,
    lexicalise,
    linearise,
    orthography,
    realise,
)

# Each row gives the complete readings for one place, independently of the
# converter's lexicon and rules. The first entry in every row is silent.
PLACES = [
    " せん にせん さんぜん よんせん ごせん ろくせん ななせん はっせん きゅうせん",
    " ひゃく にひゃく さんびゃく よんひゃく ごひゃく ろっぴゃく ななひゃく はっぴゃく きゅうひゃく",
    " じゅう にじゅう さんじゅう よんじゅう ごじゅう ろくじゅう ななじゅう はちじゅう きゅうじゅう",
    " いち に さん よん ご ろく なな はち きゅう",
]


def parse_kanji(text):
    """Independent left-to-right reader for the cardinal spelling."""
    if text.startswith("−"):
        return -parse_kanji(text[1:])
    digits = "零一二三四五六七八九"
    small = {"十": 10, "百": 100, "千": 1000}
    large = {"万": 10**4, "億": 10**8, "兆": 10**12}
    total = block = 0
    digit = None
    for char in text:
        if char in digits:
            if digit is not None:
                raise ValueError("adjacent digits")
            digit = digits.index(char)
        elif char in small:
            block += (1 if digit is None else digit) * small[char]
            digit = None
        else:
            total += (block + (digit or 0)) * large[char]
            block, digit = 0, None
    return total + block + (digit or 0)


class Cardinals(unittest.TestCase):
    def test_all_four_digit_blocks(self):
        rows = [row.split(" ") for row in PLACES]
        self.assertEqual([len(row) for row in rows], [10] * 4)
        for n, parts in enumerate(itertools.product(*rows)):
            result = analyse(n)
            self.assertEqual(result.hiragana, "".join(parts) or "れい", n)
            self.assertEqual(parse_kanji(result.kanji), n, n)

    def test_spellings_and_readings(self):
        examples = [
            (-608, "−六百八", "まいなすろっぴゃくはち"),
            (0, "零", "れい"), (12, "十二", "じゅうに"), (20, "二十", "にじゅう"),
            (101, "百一", "ひゃくいち"), (1_100, "千百", "せんひゃく"),
            (3_005, "三千五", "さんぜんご"), (8_800, "八千八百", "はっせんはっぴゃく"),
            (10_000, "一万", "いちまん"), (11_000, "一万千", "いちまんせん"),
            (100_000, "十万", "じゅうまん"), (10**6, "百万", "ひゃくまん"),
            (10**7, "一千万", "いっせんまん"), (10**8, "一億", "いちおく"),
            (10**8 + 3, "一億三", "いちおくさん"),
            (10**11, "一千億", "いっせんおく"),
            (10**12 + 10**4 + 8, "一兆一万八", "いっちょういちまんはち"),
            (10**15, "一千兆", "いっせんちょう"),
            (123_456_789, "一億二千三百四十五万六千七百八十九",
             "いちおくにせんさんびゃくよんじゅうごまんろくせんななひゃくはちじゅうきゅう"),
        ]
        for n, spelling, reading in examples:
            with self.subTest(n=n):
                self.assertEqual(spell(n), reading)
                self.assertEqual(spell(n, kanji=True), spelling)

    def test_trillions_depend_on_the_last_lexeme(self):
        for factor, expected in [
            (1, "いっちょう"), (2, "にちょう"), (6, "ろくちょう"),
            (8, "はっちょう"), (10, "じゅっちょう"), (11, "じゅういっちょう"),
            (18, "じゅうはっちょう"), (30, "さんじゅっちょう"),
            (100, "ひゃくちょう"), (600, "ろっぴゃくちょう"),
        ]:
            self.assertEqual(spell(factor * 10**12), expected, factor)

    def test_large_round_trips(self):
        rand = random.Random(2026)
        numbers = [rand.randrange(-LIMIT + 1, LIMIT) for _ in range(1000)]
        numbers.extend(10**i + d for i in range(1, 16) for d in (-1, 0, 1))
        numbers.extend([LIMIT - 1, 1 - LIMIT])
        for n in numbers:
            result = analyse(n)
            self.assertEqual(parse_kanji(result.kanji), n)
            self.assertRegex(result.hiragana, r"^[ぁ-ゖ]+$")

    def test_reject_invalid_input(self):
        for n in (1.0, True, False, "1", None):
            with self.assertRaises(TypeError):
                spell(n)
        for n in (-10**16, 10**16, 10**80):
            with self.assertRaises(ValueError):
                spell(n)

    def test_kanji_requires_bool(self):
        for flag in ("False", 0, 1, None):
            with self.subTest(flag=flag), self.assertRaises(TypeError):
                spell(24, kanji=flag)


class Lexicalisation(unittest.TestCase):
    def test_negative_has_a_single_unsigned_complement(self):
        expected = NegativePhrase(
            Lexeme("−", "まいなす"),
            NumeralPhrase(
                coefficient=Lexeme("三", "さん"),
                head=Lexeme("千", "せん"),
                tail=NumeralPhrase(Lexeme("六", "ろく"), Lexeme("百", "ひゃく"),
                                   Lexeme("八", "はち")),
            ),
        )
        result = analyse(-3608)
        self.assertEqual(result.lexical_tree, expected)
        self.assertEqual(result.selection.words, linearise(expected))
        self.assertEqual(result.surface, realise(result.selection))
        self.assertEqual([change.index for change in result.surface.changes], [1, 3])

    def test_explicit_one_in_a_higher_block_only(self):
        thousand = Lexeme("千", "せん")
        tree = lexicalise(compose(10_001_000))
        self.assertEqual(tree, NumeralPhrase(
            coefficient=NumeralPhrase(Lexeme("一", "いち"), thousand),
            head=Lexeme("万", "まん"),
            tail=NumeralPhrase(None, thousand),
        ))
        words = linearise(tree)
        self.assertEqual(orthography(words), "一千万千")
        self.assertEqual(realise(words).hiragana, "いっせんまんせん")

    def test_whole_word_precedes_counter_attachment(self):
        for n, context, expected in [(20, "age", Lexeme("二十歳", "はたち")),
                                     (10, "things", Lexeme("十", "とお")),
                                     (14, "day", Lexeme("十四日", "じゅうよっか"))]:
            result = analyse(n, context=context)
            self.assertEqual(result.lexical_tree, expected)
            self.assertEqual(linearise(result.lexical_tree), (expected,))
            self.assertEqual(result.surface.changes, ())
            self.assertIn("whole-word reading", result.selection.note)

    def test_counter_boundary_survives_until_realisation(self):
        tree = lexicalise(compose(21), context="age")
        two, ten, one = Lexeme("二", "に"), Lexeme("十", "じゅう"), Lexeme("一", "いち")
        age = Lexeme("歳", "さい")
        self.assertEqual(tree, CounterPhrase(NumeralPhrase(two, ten, one), age))
        words = linearise(tree)
        self.assertEqual(words, (two, ten, one, age))
        surface = realise(words)
        self.assertEqual(surface.parts, ("に", "じゅう", "いっ", "さい"))
        self.assertEqual(surface.changes[0].index, 2)
        self.assertEqual(orthography(words), "二十一歳")
        self.assertEqual(tree.numeral, lexicalise(compose(21)))

    def test_only_the_final_digit_takes_the_counter_reading(self):
        tree = lexicalise(compose(44), context="people")
        self.assertEqual(tree.numeral.coefficient, Lexeme("四", "よん"))
        self.assertEqual(tree.numeral.tail, Lexeme("四", "よ"))
        self.assertEqual(tree.counter, Lexeme("人", "にん"))
        self.assertEqual(tree.note, "Final 四 takes よ before 人.")
        self.assertEqual(realise(linearise(tree)).hiragana, "よんじゅうよにん")
        self.assertEqual(lexicalise(compose(14), context="people").numeral.tail,
                         tree.numeral.tail)


class Stages(unittest.TestCase):
    def test_implicit_one_is_still_in_the_tree(self):
        tree = compose(112)
        self.assertEqual(tree.magnitude, Place(1, 100, Place(1, 10, 2)))
        self.assertEqual(lexicalise(tree).kanji, "百十二")

    def test_trace_preserves_input(self):
        words = lexicalise(compose(3608))
        surface = realise(words)
        self.assertEqual(tuple(w.kana for w in words.words),
                         ("さん", "せん", "ろく", "ひゃく", "はち"))
        self.assertEqual(surface.hiragana, "さんぜんろっぴゃくはち")
        self.assertEqual([c.index for c in surface.changes], [0, 2])
        self.assertEqual(surface.changes[1].after, ("ろっ", "ぴゃく"))
        self.assertEqual(realise(words), surface)

    def test_both_edges_of_the_same_unit_can_change(self):
        result = analyse(600, context="long_objects")
        self.assertEqual(result.kanji, "六百本")
        self.assertEqual(tuple(w.kana for w in result.selection.words), ("ろく", "ひゃく", "ほん"))
        self.assertEqual(result.surface.parts, ("ろっ", "ぴゃっ", "ぽん"))
        first, second = result.surface.changes
        self.assertEqual(first.before, ("ろく", "ひゃく"))
        self.assertEqual(first.after, ("ろっ", "ぴゃく"))
        self.assertEqual(second.before, ("ひゃく", "ほん"))
        self.assertEqual(second.after, ("ひゃっ", "ぽん"))

    def test_boundary_edits_commute(self):
        for n in (300, 600, 800, 3_000, 8_600):
            with self.subTest(n=n):
                result = analyse(n, context="long_objects")
                words = result.selection.words
                choices = [_boundary(i, a, b) for i, (a, b) in enumerate(itertools.pairwise(words))]
                for options in itertools.product(*choices):
                    edits = tuple(edit for edit in options if edit is not None)
                    expected = _surface(words, edits)
                    for order in itertools.permutations(edits):
                        self.assertEqual(_surface(words, order), expected)

    def test_voicing_uses_the_original_neighbours(self):
        surface = analyse(3_000, context="long_objects").surface
        self.assertEqual(surface.parts, ("さん", "ぜん", "ぼん"))
        first, second = surface.changes
        self.assertEqual(first.after, ("さん", "ぜん"))
        self.assertEqual(second.before, ("せん", "ほん"))
        self.assertEqual(second.after, ("せん", "ぼん"))

    def test_overlapping_edits_cannot_silently_overwrite_each_other(self):
        # Artificial one-kana 百 leaves no room for both changes.
        words = (Lexeme("六", "ろく"), Lexeme("百", "ひ"), Lexeme("本", "ほん"))
        with self.assertRaisesRegex(ValueError, "overlapping"):
            realise(words)

    def test_negative_controls(self):
        for n in (400, 4_000, 6_000, 80, 8 * 10**8):
            self.assertEqual(analyse(n).surface.changes, (), n)

    def test_repeated_changes_in_separate_blocks(self):
        a = analyse(8800_8800)
        self.assertEqual(a.hiragana, "はっせんはっぴゃくまんはっせんはっぴゃく")
        self.assertEqual(len(a.surface.changes), 4)


class Contexts(unittest.TestCase):
    def test_same_tree_different_lexemes(self):
        tree = compose(4)
        for context, kanji, kana in [
            ("number", "四", "よん"), ("things", "四つ", "よっつ"),
            ("long_objects", "四本", "よんほん"),
            ("people", "四人", "よにん"), ("age", "四歳", "よんさい"),
            ("hour", "四時", "よじ"), ("minute", "四分", "よんぷん"),
            ("month", "四月", "しがつ"), ("day", "四日", "よっか"),
        ]:
            selection = lexicalise(tree, context=context)
            self.assertEqual(selection.kanji, kanji)
            self.assertEqual(realise(selection).hiragana, kana)

    def test_whole_words_and_productive_patterns(self):
        examples = {
            "things": {1: "ひとつ", 10: "とお"},
            "long_objects": {
                1: "いっぽん", 2: "にほん", 3: "さんぼん", 4: "よんほん", 5: "ごほん",
                6: "ろっぽん", 7: "ななほん", 8: "はっぽん", 9: "きゅうほん", 10: "じゅっぽん",
                11: "じゅういっぽん", 13: "じゅうさんぼん", 14: "じゅうよんほん",
                20: "にじゅっぽん", 26: "にじゅうろっぽん", 100: "ひゃっぽん",
                300: "さんびゃっぽん", 600: "ろっぴゃっぽん", 800: "はっぴゃっぽん",
                1_000: "せんぼん", 3_000: "さんぜんぼん", 3_604: "さんぜんろっぴゃくよんほん",
                10_000: "いちまんぼん", 10**8: "いちおくほん",
            },
            "people": {1: "ひとり", 2: "ふたり", 11: "じゅういちにん",
                       12: "じゅうににん", 14: "じゅうよにん", 40: "よんじゅうにん"},
            "age": {1: "いっさい", 8: "はっさい", 10: "じゅっさい",
                    20: "はたち", 21: "にじゅういっさい", 30: "さんじゅっさい"},
            "hour": {7: "しちじ", 9: "くじ", 12: "じゅうにじ"},
            "month": {7: "しちがつ", 9: "くがつ", 12: "じゅうにがつ"},
            "minute": {1: "いっぷん", 2: "にふん", 3: "さんぷん", 6: "ろっぷん",
                       8: "はっぷん", 10: "じゅっぷん", 21: "にじゅういっぷん",
                       30: "さんじゅっぷん", 59: "ごじゅうきゅうふん"},
            "day": {1: "ついたち", 8: "ようか", 14: "じゅうよっか", 20: "はつか",
                    24: "にじゅうよっか", 27: "にじゅうしちにち", 29: "にじゅうくにち",
                    31: "さんじゅういちにち"},
        }
        for context, cases in examples.items():
            for n, expected in cases.items():
                self.assertEqual(spell(n, context=context), expected, (context, n))
        self.assertEqual(spell(10, context="things", kanji=True), "十")
        self.assertEqual(spell(20, context="age", kanji=True), "二十歳")
        self.assertFalse(analyse(20, context="age").surface.changes)

    def test_long_object_variants(self):
        for n, expected in [
            (6, ("ろっぽん",)), (7, ("ななほん", "しちほん")),
            (8, ("はっぽん", "はちほん")), (10, ("じゅっぽん", "じっぽん")),
            (100, ("ひゃっぽん", "ひゃくほん")), (17, ("じゅうななほん", "じゅうしちほん")),
            (18, ("じゅうはっぽん", "じゅうはちほん")), (20, ("にじゅっぽん", "にじっぽん")),
            (600, ("ろっぴゃっぽん", "ろっぴゃくほん")),
            (608, ("ろっぴゃくはっぽん", "ろっぴゃくはちほん")),
            (610, ("ろっぴゃくじゅっぽん", "ろっぴゃくじっぽん")),
        ]:
            with self.subTest(n=n):
                results = analyse_all(n, context="long_objects")
                self.assertEqual(tuple(a.text for a in results), expected)
                self.assertEqual(spell(n, context="long_objects"), expected[0])

    def test_lexical_and_surface_variation(self):
        writer = Writer(kanji=True)
        nana, shichi = writer.analyse_all(7, context="long_objects")
        self.assertEqual((nana.lexemes[0], shichi.lexemes[0]), ("なな", "しち"))
        short, full = writer.analyse_all(600, context="long_objects")
        self.assertEqual(short.text, full.text)
        self.assertEqual(short.lexical_tree, full.lexical_tree)
        self.assertEqual(len(short.changes), 2)
        self.assertEqual(full.changes, short.changes[:1])

    def test_context_limits(self):
        for context, n in [("things", 11), ("people", -1), ("age", 0),
                           ("long_objects", 0), ("long_objects", -1),
                           ("hour", 13), ("minute", 60), ("month", 0),
                           ("month", 13), ("day", 32), ("unknown", 1)]:
            with self.assertRaises(ValueError):
                spell(n, context=context)

    def test_context_requires_string(self):
        for context in (None, 1, []):
            with self.subTest(context=context), self.assertRaises(TypeError):
                analyse(4, context=context)


class CommandLine(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run([sys.executable, "-m", "numerals.japanese", *args],
                              cwd=Path(__file__).resolve().parents[2],
                              text=True, capture_output=True, check=False)

    def test_explanation_uses_japanese_composition(self):
        proc = self.cli("--explain", "600")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), f"600\n{analyse(600).explain()}")
        self.assertIn("ろく + ひゃく → ろっぴゃく", proc.stdout)

    def test_modes(self):
        for args, expected in [
            (["-8", "0"], "まいなすはち\nれい"),
            (["--kanji", "300"], "三百"),
            (["--both", "600"], "六百  ろっぴゃく"),
            (["--context", "long_objects", "--all", "10"], "じゅっぽん\nじっぽん"),
            (["--context", "long_objects", "--all", "--kanji", "10"], "十本"),
            (["--context", "day", "--both", "20"], "二十日  はつか"),
        ]:
            proc = self.cli(*args)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(), expected)

    def test_output_modes_are_mutually_exclusive(self):
        for modes in itertools.combinations(("--kanji", "--both", "--explain"), 2):
            with self.subTest(modes=modes):
                proc = self.cli(*modes, "600")
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(proc.stdout, "")
                self.assertNotIn("Traceback", proc.stderr)

    def test_signed_digit_separators(self):
        proc = self.cli("--kanji", "-1_000", "0", "1_000", "-1_000_000")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.splitlines(), ["−千", "零", "千", "−百万"])

    def test_invalid_number(self):
        for args in (["1.5"], ["-1__000"], ["-1_"], ["-_1"],
                     ["--context", "month", "13"], [str(LIMIT)]):
            proc = self.cli(*args)
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn("Traceback", proc.stderr)


if __name__ == "__main__":
    unittest.main()
