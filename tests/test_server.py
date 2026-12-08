import http.client
import json
import threading
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer

from app.server import JarvisHandler
from integrations.youtube_search import ResourceSearchError


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), JarvisHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.connection = http.client.HTTPConnection(*self.server.server_address)

    def tearDown(self):
        self.connection.close()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def test_serves_chat_interface(self):
        self.connection.request("GET", "/")
        response = self.connection.getresponse()
        document = response.read()

        self.assertEqual(response.status, 200)
        self.assertIn(b"Ask Jarvis a learning question", document)
        self.assertIn(b'value="K">Kindergarten', document)
        self.assertIn(b'value="12">Grade 12', document)
        self.assertIn(b'aria-live="polite"', document)
        self.assertIn(b'Save progress locally', document)
        self.assertNotIn(b'name="student"', document)
        self.assertEqual(response.getheader("X-Content-Type-Options"), "nosniff")

    def test_chat_endpoint_returns_provider_reply(self):
        body = json.dumps({"message": "Hello", "history": [], "files": []})
        with patch("app.server.complete", return_value="Hi from Jarvis"):
            self.connection.request("POST", "/api/chat", body, {"Content-Type": "application/json"})
            response = self.connection.getresponse()

        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(response.read()), {"reply": "Hi from Jarvis"})

    def test_chat_endpoint_rejects_invalid_json(self):
        self.connection.request("POST", "/api/chat", "{")
        response = self.connection.getresponse()

        self.assertEqual(response.status, 400)
        self.assertIn("valid JSON", json.loads(response.read())["error"])

    def test_chat_endpoint_uses_grade_language_and_teaching_style(self):
        body = json.dumps({
            "message": "Explícame fracciones",
            "history": [],
            "files": [],
            "grade": "4",
            "language": "es",
            "teaching_mode": "steps",
        })
        with patch("app.server.complete", return_value="Paso uno") as provider:
            self.connection.request("POST", "/api/chat", body, {"Content-Type": "application/json"})
            response = self.connection.getresponse()

        self.assertEqual(response.status, 200)
        messages = provider.call_args.args[0]
        self.assertIn("Respond in Spanish", messages[0]["content"])
        self.assertIn("numbered solution", messages[0]["content"])

    def test_quiz_endpoint_returns_validated_quiz_json(self):
        quiz = (
            '{"title":"Math","questions":['
            '{"question":"Q1","choices":["A","B"],"answer_index":0,"explanation":"A."},'
            '{"question":"Q2","choices":["A","B"],"answer_index":1,"explanation":"B."},'
            '{"question":"Q3","choices":["A","B"],"answer_index":0,"explanation":"A."}]}'
        )
        body = json.dumps({"message": "Fractions", "teaching_mode": "quiz"})
        with patch("app.server.complete", return_value=quiz) as provider:
            self.connection.request("POST", "/api/chat", body, {"Content-Type": "application/json"})
            response = self.connection.getresponse()

        payload = json.loads(response.read())
        self.assertEqual(response.status, 200)
        self.assertEqual(payload["quiz"]["title"], "Math")
        self.assertTrue(provider.call_args.kwargs["json_mode"])

    def test_quiz_endpoint_rejects_malformed_provider_output(self):
        body = json.dumps({"message": "Fractions", "teaching_mode": "quiz"})
        with patch("app.server.complete", return_value='{"questions":[]}'):
            self.connection.request("POST", "/api/chat", body, {"Content-Type": "application/json"})
            response = self.connection.getresponse()

        self.assertEqual(response.status, 502)
        self.assertIn("incomplete quiz", json.loads(response.read())["error"])

    def test_resource_search_receives_only_topic_grade_and_language(self):
        body = json.dumps({"topic": "photosynthesis", "grade": "6", "language": "en"})
        with patch("app.server.search_videos", return_value=[{
            "title": "Photosynthesis",
            "channel": "Science Class",
            "description": "A lesson",
            "published_at": "",
            "url": "https://www.youtube.com/watch?v=abcdefghijk",
        }]) as search:
            self.connection.request("POST", "/api/resources", body, {"Content-Type": "application/json"})
            response = self.connection.getresponse()

        self.assertEqual(response.status, 200)
        self.assertEqual(search.call_args.args, ("photosynthesis", "6", "en"))
        self.assertEqual(json.loads(response.read())["safe_search"], "strict")

    def test_resource_search_rejects_chat_and_file_contents(self):
        body = json.dumps({"topic": "fractions", "files": [{"name": "notes.txt", "content": "private"}]})
        with patch("app.server.search_videos") as search:
            self.connection.request("POST", "/api/resources", body, {"Content-Type": "application/json"})
            response = self.connection.getresponse()

        self.assertEqual(response.status, 400)
        self.assertIn("Only a learning topic", json.loads(response.read())["error"])
        search.assert_not_called()

    def test_progress_has_no_remote_storage_endpoint(self):
        self.connection.request(
            "POST",
            "/api/progress",
            json.dumps({"topicsExplored": 1, "quizAnswersCorrect": 1}),
            {"Content-Type": "application/json"},
        )
        response = self.connection.getresponse()

        self.assertEqual(response.status, 404)

    def test_missing_resource_provider_is_not_success_shaped(self):
        body = json.dumps({"topic": "fractions", "grade": "4", "language": "auto"})
        with patch("app.server.search_videos", side_effect=ResourceSearchError("Video search is not configured.")):
            self.connection.request("POST", "/api/resources", body, {"Content-Type": "application/json"})
            response = self.connection.getresponse()

        self.assertEqual(response.status, 503)
        self.assertEqual(json.loads(response.read()), {"error": "Video search is not configured."})


if __name__ == "__main__":
    unittest.main()
