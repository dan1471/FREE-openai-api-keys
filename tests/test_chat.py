import unittest

from assistant.chat import ChatInputError, answer, build_messages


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


if __name__ == "__main__":
    unittest.main()
