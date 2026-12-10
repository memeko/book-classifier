import unittest

from book_classification import author_mark, first_surname


class ClassificationTests(unittest.TestCase):
    def test_two_letter_mark(self):
        self.assertEqual(author_mark("Абрамов"), "02")

    def test_one_letter_fallback(self):
        self.assertEqual(author_mark("Гоголь"), "04")

    def test_empty_and_non_cyrillic(self):
        self.assertEqual(author_mark(""), "00")
        self.assertEqual(author_mark("Smith"), "00")

    def test_first_surname(self):
        self.assertEqual(first_surname("Петров И.И., Сидоров А.А."), "Петров")


if __name__ == "__main__":
    unittest.main()
