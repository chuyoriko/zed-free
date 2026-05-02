# zed-llm-token

A simple Python script to fetch a Zed LLM JWT token from your local machine — automatically reading credentials from **Windows Credential Manager** and **Zed's local SQLite database**.

## How It Works

When you sign in to [Zed](https://zed.dev), it stores your auth credential in Windows Credential Manager under the target `zed:url=https://zed.dev`. It also stores a `system_id` in a local SQLite database.

This script:
1. Reads your `client_token` from Windows Credential Manager
2. Reads your `system_id` from Zed's local SQLite DB
3. POSTs to `https://cloud.zed.dev/client/llm_tokens`
4. Returns a signed JWT token you can use to call Zed's LLM API

## Requirements

- Windows
- Python 3.x
- Zed editor installed and signed in (at least once)

```
pip install requests
```

## Files

| File | Description |
|---|---|
| `llm_tokens.py` | Fetch a Zed LLM JWT token from local credentials |
| `completions.py` | Use the JWT to call Claude via Zed's `/completions` endpoint |

---

## llm_tokens.py

Fetches a fresh JWT token using your locally stored Zed credentials.

```bash
python llm_tokens.py
```

### Example Output

```
[*] User ID  : 782949
[*] Token    : {"version":2,"id":"client_token_...","token":"..."}

[*] System ID: 0c88ed23-0dec-4bc6-a51d-bf7e4e5b6b45

Status Code : 200
Response    :
{
  "token": "eyJhbGciOiJIUzI1NiJ9.eyJleHAiOj..."
}
```

---

## completions.py

Uses the JWT token to send a message to Claude through Zed's `/completions` API with **streaming response**.

```bash
python completions.py
```

### Example Output

```
[*] JWT OK

Status: 200

==================================================
RESPONSE:

Nama saya adalah **Claude**, asisten AI yang dibuat oleh **Anthropic**. 😊

Ada yang boleh saya bantu?

==================================================
[*] Selesai. Total: 101 chars
```

To change the prompt, edit the `MESSAGES` list in `completions.py`:

```python
MESSAGES = [
    {"role": "user", "content": [{"type": "text", "text": "your prompt here"}]}
]
```

You can also switch models by changing the `model` field:

```python
"model": "claude-opus-4-5"   # or claude-sonnet-4-6, etc.
```

---

## Full Pipeline

```
Zed Credential Manager
        |
        v
  llm_tokens.py  -->  JWT Token
                            |
                            v
                    completions.py  -->  Claude Response (streaming)
```

## Notes

- The JWT token expires in **~1 hour**
- You must have Zed installed and have logged in at least once for credentials to exist
- No credentials are hardcoded — everything is read dynamically from your local machine
- Streaming response is parsed from Zed's custom `{"event": {...}}` format

## Disclaimer

This script is intended for **personal use and educational purposes only**.  
It reads credentials that belong to your own Zed account on your own machine.
