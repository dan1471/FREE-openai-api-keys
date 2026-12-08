"""Local HTTP server for the Jarvis chat interface."""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from assistant.chat import ChatInputError, QuizFormatError, answer, parse_quiz
from integrations.openai_client import ProviderError, complete
from integrations.youtube_search import ResourceSearchError, search_videos

STATIC_DIR = Path(__file__).parent / "static"
MAX_REQUEST_BYTES = 700_000


class JarvisHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        static_files = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
            "/styles.css": ("styles.css", "text/css; charset=utf-8"),
        }
        asset = static_files.get(path)
        if asset is None:
            self.send_error(404)
            return
        filename, content_type = asset
        content = (STATIC_DIR / filename).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        path = urlsplit(self.path).path
        if path not in {"/api/chat", "/api/resources"}:
            self._send_json(404, {"error": "Not found."})
            return
        try:
            content_length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            self._send_json(400, {"error": "A valid Content-Length header is required."})
            return
        if content_length < 0 or content_length > MAX_REQUEST_BYTES:
            self._send_json(413, {"error": "The chat request is too large."})
            return

        try:
            payload = json.loads(self.rfile.read(content_length).decode("utf-8"))
            if not isinstance(payload, dict):
                raise ChatInputError("The request must be a JSON object.")
            if path == "/api/resources":
                if set(payload) - {"topic", "grade", "language"}:
                    raise ChatInputError("Only a learning topic, grade, and language may be sent to video search.")
                resources = search_videos(
                    payload.get("topic"),
                    payload.get("grade", "not_specified"),
                    payload.get("language", "auto"),
                )
                self._send_json(200, {"source": "YouTube", "safe_search": "strict", "resources": resources})
                return

            if set(payload) - {"message", "history", "files", "grade", "language", "teaching_mode"}:
                raise ChatInputError("The chat request contains unsupported fields.")
            teaching_mode = payload.get("teaching_mode", "teach")
            response = answer(
                payload.get("message"),
                payload.get("history", []),
                payload.get("files", []),
                complete,
                payload.get("grade", "not_specified"),
                payload.get("language", "auto"),
                teaching_mode,
            )
            result = {"quiz": parse_quiz(response)} if teaching_mode == "quiz" else {"reply": response}
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(400, {"error": "The chat request must contain valid JSON."})
            return
        except ChatInputError as error:
            self._send_json(400, {"error": str(error)})
            return
        except QuizFormatError as error:
            self._send_json(502, {"error": str(error)})
            return
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return
        except ProviderError as error:
            status = 503 if "OPENAI_API_KEY is not set" in str(error) else 502
            self._send_json(status, {"error": str(error)})
            return
        except ResourceSearchError as error:
            status = 503 if "not configured" in str(error) else 502
            self._send_json(status, {"error": str(error)})
            return

        self._send_json(200, result)

    def _send_json(self, status: int, payload: dict[str, object]):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        print(f"Jarvis: {format % args}")


def main():
    host = "127.0.0.1"
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), JarvisHandler)
    print(f"Jarvis is running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Jarvis.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
