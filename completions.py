import ctypes
import ctypes.wintypes as wt
import requests
import json
import sqlite3
import uuid
import sys

# Force UTF-8 output
sys.stdout.reconfigure(encoding='utf-8')

CRED_TYPE_GENERIC = 1

class CREDENTIAL_ATTRIBUTE(ctypes.Structure):
    _fields_ = [('Keyword', wt.LPWSTR), ('Flags', wt.DWORD),
                ('ValueSize', wt.DWORD), ('Value', ctypes.POINTER(wt.BYTE))]

class CREDENTIAL(ctypes.Structure):
    _fields_ = [
        ('Flags', wt.DWORD), ('Type', wt.DWORD), ('TargetName', wt.LPWSTR),
        ('Comment', wt.LPWSTR), ('LastWritten', wt.FILETIME),
        ('CredentialBlobSize', wt.DWORD), ('CredentialBlob', ctypes.POINTER(wt.BYTE)),
        ('Persist', wt.DWORD), ('AttributeCount', wt.DWORD),
        ('Attributes', ctypes.POINTER(CREDENTIAL_ATTRIBUTE)),
        ('TargetAlias', wt.LPWSTR), ('UserName', wt.LPWSTR)
    ]

def get_zed_credential():
    advapi32 = ctypes.windll.advapi32
    cred_ptr = ctypes.POINTER(CREDENTIAL)()
    if advapi32.CredReadW('zed:url=https://zed.dev', CRED_TYPE_GENERIC, 0, ctypes.byref(cred_ptr)):
        cred = cred_ptr.contents
        blob = bytes(cred.CredentialBlob[i] for i in range(cred.CredentialBlobSize))
        return cred.UserName, blob.decode('utf-8')
    raise RuntimeError("Credential tidak jumpa")

def get_system_id():
    try:
        conn = sqlite3.connect(r'C:\Users\Riko\AppData\Local\Zed\db\0-global\db.sqlite')
        cur = conn.cursor()
        cur.execute("SELECT value FROM kv_store WHERE key='system_id'")
        row = cur.fetchone()
        conn.close()
        return row[0] if row else str(uuid.uuid4())
    except:
        return str(uuid.uuid4())

def get_llm_jwt(user_id, client_token, system_id):
    r = requests.post("https://cloud.zed.dev/client/llm_tokens",
        headers={
            "x-zed-system-id": system_id,
            "Content-Type": "application/json",
            "Authorization": f"{user_id} {client_token}",
            "Accept": "*/*",
            "User-Agent": "Zed/1.0.0+stable.257.5ec84a926ef83865afb92d2a3d1ca3b419572cf9 (windows; x86_64)",
        },
        json={"organization_id": None}
    )
    if r.status_code == 200:
        return r.json()["token"]
    raise RuntimeError(f"Gagal dapat JWT: {r.status_code} {r.text}")

ZED_UA  = "Zed/1.0.0+stable.257.5ec84a926ef83865afb92d2a3d1ca3b419572cf9 (windows; x86_64)"
ZED_VER = "1.0.0+stable.257.5ec84a926ef83865afb92d2a3d1ca3b419572cf9"

# ── Auth ──────────────────────────────────────────────────────────────────────
user_id, client_token = get_zed_credential()
system_id = get_system_id()
jwt = get_llm_jwt(user_id, client_token, system_id)
print("[*] JWT OK\n")

# ── Prompt — tukar kat sini ───────────────────────────────────────────────────
MESSAGES = [
    {"role": "user", "content": [{"type": "text", "text": "nama kau apa"}]}
]

# ── Request ───────────────────────────────────────────────────────────────────
payload = {
    "thread_id": str(uuid.uuid4()),
    "prompt_id": str(uuid.uuid4()),
    "provider": "anthropic",
    "model": "claude-sonnet-4-6",
    "provider_request": {
        "model": "claude-sonnet-4-6",
        "max_tokens": 1024,
        "messages": MESSAGES,
    }
}

response = requests.post(
    "https://cloud.zed.dev/completions",
    headers={
        "x-zed-version": ZED_VER,
        "Content-Type": "application/json",
        "Authorization": f"Bearer {jwt}",
        "x-zed-client-supports-status-messages": "true",
        "x-zed-client-supports-stream-ended-request-completion-status": "true",
        "Accept": "*/*",
        "User-Agent": ZED_UA,
    },
    json=payload,
    stream=True
)

print(f"Status: {response.status_code}\n")
print("=" * 50)
print("RESPONSE:")
print()

# ── Parse Zed stream format: {"event": {...}} ─────────────────────────────────
full_text = ""
for line in response.iter_lines():
    if not line:
        continue
    decoded = line.decode("utf-8")
    try:
        obj = json.loads(decoded)
        event = obj.get("event", {})
        etype = event.get("type", "")

        if etype == "content_block_delta":
            delta = event.get("delta", {})
            text = delta.get("text", "")
            print(text, end="", flush=True)
            full_text += text

        elif etype == "message_stop":
            break

    except json.JSONDecodeError:
        pass

print("\n")
print("=" * 50)
print(f"[*] Selesai. Total: {len(full_text)} chars")
