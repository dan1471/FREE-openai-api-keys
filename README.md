# Jarvis for learning

Jarvis is a local-first K–12 learning assistant. Choose a grade from kindergarten through grade 12, ask in a supported language, and choose a teaching style: a guided lesson, theory, practical examples, step-by-step help, short notes, or an interactive three-question quiz. Attach supported text/code files for practical or theoretical questions about their contents.

## Requirements

- Python 3.10 or newer
- An OpenAI API key with access to the Chat Completions API
- Optional: a YouTube Data API v3 key to enable video discovery

## Run locally

Set credentials in your local environment, then start the app from the repository root.

**PowerShell**

```powershell
$env:OPENAI_API_KEY = "your-key"
# Optional; video search is unavailable without this key.
$env:YOUTUBE_API_KEY = "your-youtube-data-api-key"
python -m app.server
```

**macOS / Linux**

```sh
export OPENAI_API_KEY="your-key"
# Optional; video search is unavailable without this key.
export YOUTUBE_API_KEY="your-youtube-data-api-key"
python -m app.server
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Optionally set `OPENAI_MODEL` to another compatible Chat Completions model or `PORT` to change the local port. The app binds to `127.0.0.1`. Credentials are read by the server and never sent to the browser. Do not commit credentials; use GitHub repository secrets only for workflows that need them.

## Learning features

- **Grade adaptation:** Prompt guidance changes across K–2, 3–5, 6–8, and 9–12. If no grade is selected, Jarvis uses clear, age-neutral language.
- **Multilingual text:** Choose automatic language matching or English, Spanish, French, Portuguese, Hindi, Urdu, Arabic, or Chinese. The tutor prompt follows that choice.
- **Teacher-like help:** The default lesson includes a short explanation, worked example, numbered steps, revision notes, and a quick check. Other styles focus on theory, examples, steps, notes, or an interactive quiz.
- **File questions:** Attach up to five `.txt`, `.md`, `.py`, `.json`, `.csv`, `.html`, `.css`, or `.js` files (100 KB each, 300 KB total). Files are read in the browser and sent to OpenAI with the current question.
- **Video discovery:** When `YOUTUBE_API_KEY` is configured, Jarvis searches YouTube for the topic, selected grade, and language only. Requests use YouTube's `safeSearch=strict` filter and return up to five attributable results (title, channel, date, and description). Results open on YouTube; Jarvis does not embed or autoplay videos. No results are fabricated when search is not configured.
- **Progress:** A user-configurable browser-local setting stores only aggregate topic and correct-quiz counts in this browser on this device. It stores no names, questions, files, grade choice, or account identifier. Turn it off to remove saved totals, or use **Clear progress**. Progress is never sent to the server or synchronized.

## Privacy and limitations

Jarvis does not ask for a student name, school, address, contact details, account credentials, or other identifying information. Do not enter personal or sensitive details into chat, files, or video searches. Chat messages and attached file text are sent to OpenAI to generate answers; only the separate learning topic, grade, and language are sent to YouTube for resource search. Both providers process requests under their own terms and privacy policies. This app does not save conversations or files on the server; chat history lasts only until the page is closed.

Voice interaction is not included: this MVP has no voice capture, speech recognition, or speech synthesis integration. It is intentionally limited to text.

Jarvis can make mistakes and is not a substitute for a teacher. Review learning resources before assigning or relying on them.

## Project layout

- `app/` — local web server and responsive learning interface
- `assistant/` — grade/language-aware teaching prompts, file validation, and quiz response validation
- `integrations/` — OpenAI chat and optional YouTube video search clients
- `tests/` — focused standard-library tests

## Run tests

```sh
python -m unittest discover -s tests -v
```

## Security

Use your own authorized API credentials. Never publish API keys or other secrets in source files, commits, issues, or logs. Uploaded files may contain sensitive information; only attach files you are comfortable sending to OpenAI. Video search rejects email addresses and phone-number-like queries, but avoid putting identifying details into topic searches.
