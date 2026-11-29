"""Feature: built-in maths (calculate)."""
import unittest

from chatnoir_agent import calculate

ERR = "I can't calculate that one."


class TestOperators(unittest.TestCase):
    def test_symbols(self):
        cases = {"2+2": "4", "9-12": "-3", "6*7": "42", "10/4": "2.5", "7//2": "3",
                 "10 % 3": "1", "2**8": "256", "2^10": "1024", "3 x 4": "12",
                 "3 × 4": "12", "8 ÷ 2": "4"}
        for q, want in cases.items():
            self.assertEqual(calculate(q), want, q)

    def test_words(self):
        cases = {"7 plus 5": "12", "9 minus 12": "-3", "6 times 7": "42",
                 "6 multiplied by 7": "42", "20 divided by 5": "4", "9 over 3": "3"}
        for q, want in cases.items():
            self.assertEqual(calculate(q), want, q)

    def test_question_prefixes(self):
        for q in ("what is 2+3", "what's 2+3", "whats 2+3", "calculate 2+3",
                  "compute 2+3", "solve 2+3", "2+3 =", "2+3 equals", "what is 2 + 3 ?"):
            self.assertEqual(calculate(q), "5", q)

    def test_precedence_and_parentheses(self):
        self.assertEqual(calculate("2+3*4"), "14")
        self.assertEqual(calculate("(2+3)*4"), "20")
        self.assertEqual(calculate("((1+1)*(2+2))"), "8")

    def test_unary_and_decimals(self):
        self.assertEqual(calculate("-5+10"), "5")
        self.assertEqual(calculate("+5*2"), "10")
        self.assertEqual(calculate("0.1+0.2"), "0.3")
        self.assertEqual(calculate("1.5*2"), "3")
        self.assertEqual(calculate("1/3"), "0.3333333333")

    def test_case_insensitive(self):
        self.assertEqual(calculate("WHAT IS 4 TIMES 5"), "20")


class TestErrorsAndSafety(unittest.TestCase):
    def test_divide_and_modulo_by_zero(self):
        for q in ("10/0", "10//0", "10 % 0"):
            self.assertEqual(calculate(q), ERR, q)

    def test_huge_exponent_rejected(self):
        self.assertEqual(calculate("9**999"), ERR)
        self.assertEqual(calculate("2^101"), ERR)
        self.assertEqual(calculate("2^100"), str(2 ** 100))

    def test_bad_syntax(self):
        self.assertEqual(calculate("2+*3"), ERR)
        self.assertEqual(calculate("(2+3"), ERR)

    def test_not_maths_returns_none(self):
        for q in ("hello", "what is pi", "capital of france", "what is 5", "", "1999", "-5"):
            self.assertIsNone(calculate(q), q)

    def test_rejects_code(self):
        for q in ("__import__('os')", "2+__import__('os')", "open('x')", "2+a", "[1]*3"):
            self.assertIsNone(calculate(q), q)


if __name__ == "__main__":
    unittest.main()
