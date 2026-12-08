import json
import os
import unittest
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

from integrations.youtube_search import ResourceSearchError, search_videos


class YouTubeSearchTests(unittest.TestCase):
    def test_requests_strict_educational_video_results_with_attribution(self):
        body = {
            "items": [
                {
                    "id": {"videoId": "abcdefghijk"},
                    "snippet": {
                        "title": "Photosynthesis for Grade 6",
                        "description": "A lesson about how plants make food.",
                        "channelTitle": "Science Class",
                        "publishedAt": "2025-01-02T00:00:00Z",
                    },
                },
                {"id": {"videoId": "not-a-valid-id"}, "snippet": {"title": "Ignore", "channelTitle": "Unknown"}},
            ]
        }
        response = unittest.mock.MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(body).encode()
        with patch.dict(os.environ, {"YOUTUBE_API_KEY": "test-key"}):
            with patch("integrations.youtube_search.urlopen", return_value=response) as urlopen:
                results = search_videos("photosynthesis", "6", "en")

        params = parse_qs(urlsplit(urlopen.call_args.args[0].full_url).query)
        self.assertEqual(params["safeSearch"], ["strict"])
        self.assertEqual(params["type"], ["video"])
        self.assertEqual(params["relevanceLanguage"], ["en"])
        self.assertEqual(params["maxResults"], ["5"])
        self.assertEqual(results, [
            {
                "title": "Photosynthesis for Grade 6",
                "channel": "Science Class",
                "description": "A lesson about how plants make food.",
                "published_at": "2025-01-02T00:00:00Z",
                "url": "https://www.youtube.com/watch?v=abcdefghijk",
            }
        ])

    def test_does_not_send_email_or_phone_as_a_search_query(self):
        with patch.dict(os.environ, {"YOUTUBE_API_KEY": "test-key"}):
            with patch("integrations.youtube_search.urlopen") as urlopen:
                with self.assertRaisesRegex(ValueError, "learning topic only"):
                    search_videos("photosynthesis student@example.com", "6", "en")
                with self.assertRaisesRegex(ValueError, "learning topic only"):
                    search_videos("photosynthesis 555-123-4567", "6", "en")
        urlopen.assert_not_called()

    def test_requires_optional_api_key_without_fabricating_resources(self):
        with patch.dict(os.environ, {}, clear=True):
            with patch("integrations.youtube_search.urlopen") as urlopen:
                with self.assertRaisesRegex(ResourceSearchError, "not configured"):
                    search_videos("fractions", "4", "auto")
        urlopen.assert_not_called()

    def test_rejects_unreasonable_search_and_grade_values(self):
        with patch.dict(os.environ, {"YOUTUBE_API_KEY": "test-key"}):
            with self.assertRaisesRegex(ValueError, "160 characters"):
                search_videos("x" * 161, "4", "en")
            with self.assertRaisesRegex(ValueError, "grade"):
                search_videos("fractions", "13", "en")


if __name__ == "__main__":
    unittest.main()
