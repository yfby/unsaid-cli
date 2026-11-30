# Unsaid

A small prototype that helps you say difficult things without sounding rude or
being easy to misread. Give it a draft you want to polish, or just describe what
you are trying to say — it prints one message, ready to copy and send.

Good for setting boundaries, declining invitations, and expressing disappointment.

## Setup

```bash
uv sync
cp .env.example .env
# edit .env and replace the placeholder with your key
```

You can also `export GEMINI_API_KEY="your-api-key"` instead of using `.env`;
shell variables take precedence over `.env` values. `GOOGLE_API_KEY` works too.
Placeholder values copied straight from `.env.example` are treated as "no key",
so you get a clear setup message instead of a failed API call.
The default model is `gemini-4-hydrogen`; override it with `--model` or
`UNSAID_MODEL`.

If the primary model returns HTTP 503 (high demand), Unsaid automatically
tries the next model: `gemini-3.5-flash-lite` by default. Set
`UNSAID_FALLBACK_MODELS` to a comma-separated list to change the fallback chain.

## Usage

Interactive mode — it asks for the scenario, relationship, tone, then your draft
(or, if you leave the draft blank, what you want to say):

```bash
uv run unsaid
```

One-shot mode — useful for quick tests and scripts:

```bash
uv run unsaid --intent "decline a colleague's Friday drinks invitation, need to pick up my kid" \
  --scenario decline --relationship colleague --tone gentle

uv run unsaid --draft "Stop asking me to babysit every weekend. I'm tired of being the default." \
  --scenario boundary --relationship family
```

`--draft` and `--intent` can be combined. At least one is required. The tool prints
only the rewritten message to stdout; prompts and errors go to stderr.

## Web app

```bash
uv run unsaid-web
```

Then open <http://127.0.0.1:5000>. Pick the scenario, relationship and tone, paste a
draft (or describe what you want to say), and submit. Use `FLASK_HOST`, `FLASK_PORT`
and `FLASK_DEBUG=1` to change the development server settings.

The page checks whether a Gemini key is configured on each load and before every
request: if there is no key in `.env` or your shell, it shows a setup notice. You can
either add the key there or paste one into the API key field for a single request —
the form checks that a key was supplied and never stores or displays it again. An
invalid key is reported as an error from Gemini when you submit.

## How it works

`src/unsaid/prompts.py` holds the system instruction and a few worked examples.
`src/unsaid/service.py` makes a Gemini call with a Pydantic response schema
containing a single field, so the reply is just the message. On HTTP 503 it retries
with the fallback models. The CLI prints that field; `src/unsaid/web.py` renders it
as a Flask page with a copy button.

## Tests

```bash
uv run pytest
```
