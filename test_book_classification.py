import unittest
from book_classification import author_entry_word, author_mark, compose_indices


class ClassificationTests(unittest.TestCase):
    def test_author_marks(self):
        self.assertEqual(author_mark("Книга", "Иванов И.И.")[0], "И20")
        self.assertEqual(author_mark("Книга", "Толстой Л.Н.")[0], "Т53")
        self.assertEqual(author_mark("Книга", "Петров П.П.")[0], "П30")

    def test_ambiguous_initial_uses_hyphen(self):
        self.assertTrue(author_mark("Книга", "Орлов А.А.")[0].startswith("О-"))

    def test_four_authors_use_title(self):
        word, rule = author_entry_word("Современная педагогика", "А А., Б Б., В В., Г Г.")
        self.assertEqual(word, "Современная"); self.assertIn("4+", rule)

    def test_no_author_uses_title(self):
        self.assertEqual(author_entry_word("Русская история", "")[0], "Русская")

    def test_compound_indices(self):
        self.assertEqual(compose_indices("004.43", "32.973.26-018.1", "Учебное пособие для вуза", "Студенты вузов"), ("004.43(075.8)", "32.973.26-018.1я73"))

    def test_school_and_college_study_aids(self):
        self.assertEqual(compose_indices("004.43", "32.973.26-018.1", "Учебное пособие для средней школы", "Школьники"), ("004.43(075.3)", "32.973.26-018.1я721"))
        self.assertEqual(compose_indices("004.43", "32.973.26-018.1", "Учебное пособие для СПО", "Студенты вузов"), ("004.43(075.32)", "32.973.26-018.1я723"))


if __name__ == "__main__": unittest.main()
