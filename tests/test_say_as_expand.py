"""Tests for say_as_expand.

    pip install -e .
    python -m unittest discover -s tests
    # or: pytest
"""
import unittest

from say_as_expand import expand_say_as


class TestPassthrough(unittest.TestCase):
    def test_no_tags_returns_unchanged(self):
        self.assertEqual(expand_say_as('Hello world.'), 'Hello world.')

    def test_empty_text(self):
        self.assertEqual(expand_say_as(''), '')

    def test_unknown_interpret_as_keeps_inner_text(self):
        text = '<say-as interpret-as="bogus">123</say-as>'
        self.assertEqual(expand_say_as(text), '123')

    def test_missing_interpret_as_keeps_inner_text(self):
        self.assertEqual(expand_say_as('<say-as>123</say-as>'), '123')


class TestCardinal(unittest.TestCase):
    def test_simple(self):
        self.assertEqual(
            expand_say_as('I have <say-as interpret-as="cardinal">5</say-as> apples.'),
            'I have five apples.',
        )

    def test_thousands(self):
        self.assertEqual(
            expand_say_as('<say-as interpret-as="cardinal">1234</say-as>'),
            'one thousand two hundred thirty-four',
        )

    def test_with_commas(self):
        self.assertEqual(
            expand_say_as('<say-as interpret-as="cardinal">1,234</say-as>'),
            'one thousand two hundred thirty-four',
        )

    def test_decimal(self):
        self.assertEqual(
            expand_say_as('<say-as interpret-as="cardinal">3.14</say-as>'),
            'three point one four',
        )

    def test_negative(self):
        self.assertEqual(
            expand_say_as('<say-as interpret-as="cardinal">-7</say-as>'),
            'negative seven',
        )

    def test_million(self):
        self.assertEqual(
            expand_say_as('<say-as interpret-as="cardinal">2500000</say-as>'),
            'two million five hundred thousand',
        )

    def test_zero(self):
        self.assertEqual(
            expand_say_as('<say-as interpret-as="cardinal">0</say-as>'),
            'zero',
        )

    def test_alias_number(self):
        self.assertEqual(
            expand_say_as('<say-as interpret-as="number">42</say-as>'),
            'forty-two',
        )


class TestOrdinal(unittest.TestCase):
    def test_first(self):
        self.assertEqual(
            expand_say_as('<say-as interpret-as="ordinal">1</say-as>'),
            'first',
        )

    def test_second_and_third(self):
        self.assertEqual(
            expand_say_as('<say-as interpret-as="ordinal">2</say-as>'),
            'second',
        )
        self.assertEqual(
            expand_say_as('<say-as interpret-as="ordinal">3</say-as>'),
            'third',
        )

    def test_fifth(self):
        self.assertEqual(
            expand_say_as('<say-as interpret-as="ordinal">5</say-as>'),
            'fifth',
        )

    def test_twelfth(self):
        self.assertEqual(
            expand_say_as('<say-as interpret-as="ordinal">12</say-as>'),
            'twelfth',
        )

    def test_twentieth(self):
        self.assertEqual(
            expand_say_as('<say-as interpret-as="ordinal">20</say-as>'),
            'twentieth',
        )

    def test_twenty_first(self):
        self.assertEqual(
            expand_say_as('<say-as interpret-as="ordinal">21</say-as>'),
            'twenty-first',
        )

    def test_one_hundredth(self):
        self.assertEqual(
            expand_say_as('<say-as interpret-as="ordinal">100</say-as>'),
            'one hundredth',
        )


class TestDate(unittest.TestCase):
    def test_iso_date(self):
        result = expand_say_as('<say-as interpret-as="date">2026-04-26</say-as>')
        self.assertIn('April', result)
        self.assertIn('twenty-sixth', result)
        self.assertIn('twenty twenty-six', result)

    def test_us_format_default(self):
        result = expand_say_as('<say-as interpret-as="date">12/05/2026</say-as>')
        self.assertIn('December', result)
        self.assertIn('fifth', result)

    def test_dmy_format_attribute(self):
        result = expand_say_as(
            '<say-as interpret-as="date" format="dmy">26/04/2026</say-as>'
        )
        self.assertIn('April', result)
        self.assertIn('twenty-sixth', result)

    def test_year_2007_speak(self):
        result = expand_say_as('<say-as interpret-as="date">2007-01-01</say-as>')
        self.assertIn('two thousand seven', result)

    def test_year_1999_speak(self):
        result = expand_say_as('<say-as interpret-as="date">1999-12-31</say-as>')
        self.assertIn('nineteen ninety-nine', result)

    def test_invalid_date_falls_back(self):
        result = expand_say_as('<say-as interpret-as="date">not a date</say-as>')
        self.assertEqual(result, 'not a date')


class TestTime(unittest.TestCase):
    def test_morning(self):
        result = expand_say_as('<say-as interpret-as="time">09:30</say-as>')
        self.assertIn('nine thirty', result)
        self.assertIn('AM', result)

    def test_afternoon_24h(self):
        result = expand_say_as('<say-as interpret-as="time">14:30</say-as>')
        self.assertIn('two thirty', result)
        self.assertIn('PM', result)

    def test_oclock(self):
        result = expand_say_as('<say-as interpret-as="time">10:00</say-as>')
        self.assertIn('o’clock', result)

    def test_oh_minutes(self):
        result = expand_say_as('<say-as interpret-as="time">09:05</say-as>')
        self.assertIn('oh five', result)

    def test_with_seconds(self):
        result = expand_say_as('<say-as interpret-as="time">10:15:30</say-as>')
        self.assertIn('thirty seconds', result)

    def test_midnight(self):
        result = expand_say_as('<say-as interpret-as="time">00:00</say-as>')
        self.assertIn('twelve', result)
        self.assertIn('AM', result)


class TestTelephone(unittest.TestCase):
    def test_us_number(self):
        result = expand_say_as(
            '<say-as interpret-as="telephone">+1-555-0123</say-as>'
        )
        self.assertIn('plus one', result)
        self.assertIn('five five five', result)
        self.assertIn('zero one two three', result)

    def test_strips_parens(self):
        result = expand_say_as(
            '<say-as interpret-as="telephone">(555) 867-5309</say-as>'
        )
        self.assertNotIn('(', result)
        self.assertIn('five five five', result)


class TestCurrency(unittest.TestCase):
    def test_dollar_with_cents(self):
        result = expand_say_as(
            '<say-as interpret-as="currency">$1,234.56</say-as>'
        )
        self.assertIn('one thousand two hundred thirty-four dollars', result)
        self.assertIn('fifty-six cents', result)

    def test_dollar_whole(self):
        result = expand_say_as('<say-as interpret-as="currency">$50</say-as>')
        self.assertIn('fifty dollars', result)
        self.assertNotIn('cents', result)

    def test_one_dollar_singular(self):
        result = expand_say_as('<say-as interpret-as="currency">$1</say-as>')
        self.assertIn('one dollar', result)
        self.assertNotIn('one dollars', result)

    def test_one_cent_singular(self):
        result = expand_say_as('<say-as interpret-as="currency">$1.01</say-as>')
        self.assertIn('one cent', result)
        self.assertNotIn('one cents', result)

    def test_euro_symbol(self):
        result = expand_say_as('<say-as interpret-as="currency">€42</say-as>')
        self.assertIn('forty-two euros', result)

    def test_explicit_currency_attr(self):
        result = expand_say_as(
            '<say-as interpret-as="currency" currency="GBP">100</say-as>'
        )
        self.assertIn('one hundred pounds', result)

    def test_yen_no_subunit(self):
        result = expand_say_as('<say-as interpret-as="currency">¥500</say-as>')
        self.assertIn('five hundred yens', result)


class TestSpellOut(unittest.TestCase):
    def test_acronym(self):
        self.assertEqual(
            expand_say_as('<say-as interpret-as="spell-out">NASA</say-as>'),
            'N A S A',
        )

    def test_mixed_with_digits(self):
        result = expand_say_as('<say-as interpret-as="spell-out">A1B2</say-as>')
        self.assertIn('A', result)
        self.assertIn('one', result)
        self.assertIn('B', result)
        self.assertIn('two', result)

    def test_alias_characters(self):
        self.assertEqual(
            expand_say_as('<say-as interpret-as="characters">FBI</say-as>'),
            'F B I',
        )


class TestMultipleTags(unittest.TestCase):
    def test_two_tags_in_one_sentence(self):
        text = (
            'On <say-as interpret-as="date">2026-04-26</say-as> we billed '
            '<say-as interpret-as="currency">$99</say-as>.'
        )
        result = expand_say_as(text)
        self.assertIn('April', result)
        self.assertIn('ninety-nine dollars', result)

    def test_nested_tag_inner_text_only(self):
        text = '<say-as interpret-as="cardinal">12</say-as> and <say-as interpret-as="ordinal">3</say-as>'
        result = expand_say_as(text)
        self.assertIn('twelve', result)
        self.assertIn('third', result)


class TestMalformed(unittest.TestCase):
    def test_unclosed_tag_left_intact(self):
        text = 'before <say-as interpret-as="cardinal">5 after'
        self.assertEqual(expand_say_as(text), text)

    def test_garbage_inner_falls_back_to_inner(self):
        result = expand_say_as(
            '<say-as interpret-as="cardinal">not a number</say-as>'
        )
        self.assertEqual(result, 'not a number')


if __name__ == '__main__':
    unittest.main()
