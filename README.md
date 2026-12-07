# Jarvis

Jarvis is a local-first text chat starter with a small file-question-answering feature. Ask a question in the browser or attach text and code files for Jarvis to use as context. The first milestone intentionally has no voice, persistent memory, or extra integrations.

## Requirements

- Python 3.10 or newer
- An OpenAI API key with access to the Chat Completions API

## Run locally

Set `OPENAI_API_KEY` in your local environment, then start the app from the repository root:

**PowerShell**

```powershell
$env:OPENAI_API_KEY = "your-key"
python -m app.server
```

**macOS / Linux**

```sh
export OPENAI_API_KEY="your-key"
python -m app.server
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Optionally set `OPENAI_MODEL` to use another compatible Chat Completions model, or `PORT` to change the local port. The API key is read by the server and is never sent to the browser. Do not commit credentials; use GitHub repository secrets only for workflows that need them.

Jarvis accepts up to five `.txt`, `.md`, `.py`, `.json`, `.csv`, `.html`, `.css`, or `.js` files per question (100 KB each, 300 KB total). Files are read in your browser and their text is sent to OpenAI with your question. Chat history exists only in the current page and is not stored between sessions.

## Project layout

- `app/` — local web server and chat interface
- `assistant/` — prompt construction, input validation, and chat behavior
- `integrations/` — OpenAI Chat Completions client
- `tests/` — focused standard-library tests

## Run tests

```sh
python -m unittest discover -s tests
```

## Security

Use your own authorized API credentials. Never publish API keys or other secrets in source files, commits, issues, or logs. Uploaded files may contain sensitive information; only attach files you are comfortable sending to the configured AI provider.
