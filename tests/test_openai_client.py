import json
import os
import unittest
from unittest.mock import patch

from integrations.openai_client import ProviderError, complete


class OpenAIClientTests(unittest.TestCase):
    def test_sends_messages_with_server_side_api_key(self):
        response = unittest.mock.MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(
            {"choices": [{"message": {"content": "Hello!"}}]}
        ).encode()
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key", "OPENAI_MODEL": "test-model"}):
            with patch("integrations.openai_client.urlopen", return_value=response) as urlopen:
                result = complete([{"role": "user", "content": "Hello"}])

        request = urlopen.call_args.args[0]
        self.assertEqual(result, "Hello!")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-key")
        self.assertEqual(json.loads(request.data)["model"], "test-model")
        self.assertEqual(json.loads(request.data)["messages"], [{"role": "user", "content": "Hello"}])

    def test_reports_missing_api_key(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ProviderError, "OPENAI_API_KEY is not set"):
                complete([])

    def test_quiz_requests_json_output(self):
        response = unittest.mock.MagicMock()
        response.__enter__.return_value.read.return_value = b'{"choices":[{"message":{"content":"{}"}}]}'
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("integrations.openai_client.urlopen", return_value=response) as urlopen:
                complete([], json_mode=True)

        payload = json.loads(urlopen.call_args.args[0].data)
        self.assertEqual(payload["response_format"], {"type": "json_object"})


if __name__ == "__main__":
    unittest.main()
