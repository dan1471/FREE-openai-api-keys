import http.client
import json
import threading
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer

from app.server import JarvisHandler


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

        self.assertEqual(response.status, 200)
        self.assertIn(b"Message Jarvis", response.read())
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


if __name__ == "__main__":
    unittest.main()
