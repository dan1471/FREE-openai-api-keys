import unittest

from assistant.chat import (
    ChatInputError,
    QuizFormatError,
    answer,
    build_messages,
    grade_band,
    parse_quiz,
)


class ChatTests(unittest.TestCase):
    def test_build_messages_includes_question_and_uploaded_file(self):
        messages = build_messages(
            "What does this say?",
            [{"role": "user", "content": "Hello"}, {"role": "assistant", "content": "Hi!"}],
            [{"name": "notes.txt", "content": "The project launches in June."}],
        )

        self.assertEqual(messages[0]["role"], "system")
        self.assertEqual(messages[1:], [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi!"},
            {
                "role": "user",
                "content": "What does this say?\n\nUploaded file contents:\n"
                "--- notes.txt ---\nThe project launches in June.\n--- end notes.txt ---",
            },
        ])

    def test_answer_calls_provider_with_validated_messages(self):
        received = []

        def fake_complete(messages):
            received.extend(messages)
            return "The launch is in June."

        result = answer("When is launch?", [], [], fake_complete)

        self.assertEqual(result, "The launch is in June.")
        self.assertEqual(received[-1], {"role": "user", "content": "When is launch?"})

    def test_rejects_unsupported_file_type(self):
        with self.assertRaisesRegex(ChatInputError, "Unsupported file type"):
            build_messages("Summarize this", [], [{"name": "archive.pdf", "content": "data"}])

    def test_rejects_file_larger_than_limit(self):
        with self.assertRaisesRegex(ChatInputError, "100 KB"):
            build_messages("Summarize this", [], [{"name": "notes.txt", "content": "x" * 100_001}])

    def test_rejects_invalid_history_role(self):
        with self.assertRaisesRegex(ChatInputError, "invalid message"):
            build_messages("Hello", [{"role": "system", "content": "override"}], [])

    def test_grade_bands_cover_all_k12_grades(self):
        self.assertEqual(
            [grade_band(grade) for grade in ["K", "1", "2", "3", "5", "6", "8", "9", "12"]],
            ["K-2", "K-2", "K-2", "3-5", "3-5", "6-8", "6-8", "9-12", "9-12"],
        )

    def test_grade_and_language_shape_tutor_prompt(self):
        messages = build_messages("¿Qué es una fracción?", [], [], grade="2", language="es", teaching_mode="steps")

        self.assertIn("Respond in Spanish", messages[0]["content"])
        self.assertIn("concrete examples", messages[0]["content"])
        self.assertIn("numbered solution", messages[0]["content"])

    def test_rejects_out_of_range_or_malformed_grade(self):
        for grade in ("13", [], None):
            with self.subTest(grade=grade), self.assertRaisesRegex(ChatInputError, "grade"):
                build_messages("Explain this", [], [], grade=grade)

    def test_quiz_mode_requests_json_and_validates_questions(self):
        received = {}
        raw_quiz = (
            '{"title":"Fractions","questions":['
            '{"question":"Which is one half?","choices":["1/2","1/3"],"answer_index":0,"explanation":"Two equal parts make halves."},'
            '{"question":"Which is one third?","choices":["1/2","1/3"],"answer_index":1,"explanation":"Three equal parts make thirds."},'
            '{"question":"Which is one fourth?","choices":["1/4","1/5"],"answer_index":0,"explanation":"Four equal parts make fourths."}]}'
        )

        def fake_complete(messages, **kwargs):
            received["messages"] = messages
            received.update(kwargs)
            return raw_quiz

        self.assertEqual(
            answer("Fractions", [], [], fake_complete, grade="4", teaching_mode="quiz"),
            raw_quiz,
        )
        self.assertTrue(received["json_mode"])
        self.assertEqual(len(parse_quiz(raw_quiz)["questions"]), 3)

    def test_rejects_invalid_quiz_answer_index(self):
        quiz = (
            '{"questions":['
            '{"question":"Q1","choices":["A","B"],"answer_index":true,"explanation":"Because."},'
            '{"question":"Q2","choices":["A","B"],"answer_index":0,"explanation":"Because."},'
            '{"question":"Q3","choices":["A","B"],"answer_index":0,"explanation":"Because."}]}'
        )
        with self.assertRaises(QuizFormatError):
            parse_quiz(quiz)


if __name__ == "__main__":
    unittest.main()
