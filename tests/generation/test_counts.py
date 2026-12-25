"""Phrase length is independent of how a speaker ranks the alternatives."""

import unittest

from numerals import (
    analyse,
    decompositions,
    english,
    japanese,
    lexeme_count,
    prefer_fewest_lexemes,
    prefer_fewest_syllables,
    readings,
    select,
    spell,
    syllable_count,
)
from numerals.english import lexicon


class Counts(unittest.TestCase):
    def test_hundreds(self):
        brief = prefer_fewest_syllables("en")
        for n, counts, winner in [
            (1900, [(4, 6), (2, 4)], "nineteen hundred"),
            (2000, [(2, 3), (2, 4)], "two thousand"),
            (2100, [(4, 6), (3, 5)], "twenty-one hundred"),
        ]:
            with self.subTest(n=n):
                trees = list(decompositions(n, "en"))
                self.assertEqual([(lexeme_count(t, "en"), syllable_count(t, "en"))
                                  for t in trees], counts)
                self.assertEqual(spell(n, "en", preference=brief), winner)
                self.assertEqual(brief(trees[1]), -counts[1][1])

    def test_syllables_break_a_lexeme_tie(self):
        self.assertEqual(spell(500_000, "en", preference=prefer_fewest_lexemes("en")),
                         "five hundred thousand")
        self.assertEqual(spell(500_000, "en", preference=prefer_fewest_syllables("en")),
                         "half a million")
        self.assertEqual(spell(1000, "en", preference=prefer_fewest_syllables("en")),
                         "one thousand")

    def test_custom_phrase_preference(self):
        def four_syllables(phrase):
            return -abs(english.syllable_count(phrase) - 4)

        choice = select(english.generate(2000), four_syllables)
        self.assertEqual(english.realise(choice), "twenty hundred")
        self.assertEqual(english.lexeme_count(choice), 2)
        self.assertEqual(english.realise(select(english.generate(2000), prefer_fewest_syllables("en"))),
                         "two thousand")

    def test_counts_include_function_words_and_signs(self):
        for n, counts in [
            (0, [(1, 2)]), (17, [(1, 3)]), (71, [(2, 4)]), (-107, [(5, 9)]),
            (6, [(1, 1), (3, 4)]), (12, [(1, 1), (2, 3), (2, 3)]),
            (1500, [(4, 6), (2, 4), (5, 6)]),
        ]:
            phrases = english.generate(n, context="things" if n in (6, 12) else "number")
            self.assertEqual([(english.lexeme_count(p), english.syllable_count(p))
                              for p in phrases], counts)

    def test_writer_counts_its_own_phrase(self):
        class Grand(english.Scale):
            @classmethod
            def vocabulary(cls):
                return {100: "hundred", 1000: "grand"}

        writer = english.Writer(scale=Grand, preference=english.FewestSyllables(overrides={"grand": 1}))
        self.assertEqual(writer.spell(2100), "two grand one hundred")
        with self.assertRaisesRegex(ValueError, "grand"):
            english.syllable_count(writer.lexicalise(1000))
        with self.assertRaisesRegex(ValueError, "positive integer"):
            english.syllable_count(writer.lexicalise(1000), overrides={"grand": 0})
        inverted = english.Writer(inverted=True, preference=prefer_fewest_syllables("en"))
        self.assertEqual(inverted.spell(2100), "two thousand one hundred")

    def test_year_readings(self):
        year = list(readings(2012, "en", context="year"))
        self.assertEqual([syllable_count(r, "en") for r in year], [5, 6, 3])
        self.assertEqual(spell(2012, "en", context="year", reading_preference=prefer_fewest_syllables("en")),
                         "twenty twelve")

    def test_metrics_match_scores_and_selected_phrases(self):
        for lang in ("en", "es", "ja"):
            for n in (0, 21, -1521, 10**9, 10**12):
                for tree in decompositions(n, lang):
                    result = analyse(tree, lang)
                    self.assertEqual(lexeme_count(tree, lang), len(result.lexemes))
                    for metric, prefer in [(lexeme_count, prefer_fewest_lexemes),
                                           (syllable_count, prefer_fewest_syllables)]:
                        count = metric(result.lexical_tree, lang)
                        self.assertEqual(metric(tree, lang), count)
                        self.assertEqual(prefer(lang)(tree), -count)

    def test_builtin_vocabulary_has_syllable_counts(self):
        for word in vars(lexicon).values():
            if isinstance(word, english.Lexeme):
                with self.subTest(lemma=word.lemma):
                    self.assertGreater(english.syllable_count(word), 0)
        for lang, limit in (("en", 42), ("es", 78), ("ja", 16)):
            for n in (*range(100), *range(100, 1000, 100), 10**limit - 1):
                self.assertGreater(syllable_count(n, lang), 0)
        for word in english.LongScale.vocabulary().values():
            self.assertGreater(english.syllable_count(english.Lexeme(word)), 0)

    def test_spanish_inflection(self):
        for n, count in [(100, 1), (101, 4), (21_000, 3), (10**6, 3), (2 * 10**6, 4)]:
            self.assertEqual(syllable_count(n, "es"), count)
        self.assertEqual(spell(10**9, "es", preference=prefer_fewest_syllables("es")), "mil millones")

    def test_japanese_counts_after_sound_changes(self):
        for n, count in [(9, 1), (10, 1), (300, 3), (600, 3), (10**8, 4), (10**12, 2)]:
            self.assertEqual(syllable_count(n, "ja"), count)
        age = analyse(20, "ja", context="age", kanji=True).lexical_tree
        self.assertEqual(syllable_count(age, "ja"), 3)

    def test_japanese_morae_and_syllables(self):
        for n, context, reading, morae, syllables in [
            (-3, "number", "まいなすさん", 6, 4),
            (0, "number", "れい", 2, 1),
            (3, "number", "さん", 2, 1),
            (9, "number", "きゅう", 2, 1),
            (600, "number", "ろっぴゃく", 4, 3),
            (3_608, "number", "さんぜんろっぴゃくはち", 10, 7),
            (10**9, "number", "じゅうおく", 4, 3),
            (10**12, "number", "いっちょう", 4, 2),
            (2, "things", "ふたつ", 3, 3),
            (3, "things", "みっつ", 3, 2),
            (10, "things", "とお", 2, 1),
            (1, "minute", "いっぷん", 4, 2),
            (21, "age", "にじゅういっさい", 7, 4),
        ]:
            with self.subTest(n=n, context=context):
                result = japanese.analyse(n, context=context, kanji=True)
                self.assertEqual(result.hiragana, reading)
                self.assertEqual(japanese.mora_count(result.lexical_tree), morae)
                self.assertEqual(japanese.syllable_count(result.lexical_tree), syllables)

    def test_japanese_adjacent_vowels(self):
        # Both readings contain /ui/. Only the second has a part boundary there.
        for n, context, parts, syllables in [
            (1, "day", ("ついたち",), 3),
            (101, "number", ("ひゃく", "いち"), 4),
        ]:
            with self.subTest(n=n, context=context):
                phrase = japanese.analyse(n, context=context).lexical_tree
                self.assertEqual(japanese.realise(phrase).parts, parts)
                self.assertEqual(japanese.syllable_count(phrase), syllables)
                self.assertEqual(japanese.mora_count(phrase), 4)
