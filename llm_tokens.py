import ctypes
import ctypes.wintypes as wt
import requests
import json

# ── Auto-baca token dari Windows Credential Manager ──────────────────────────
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
    target = 'zed:url=https://zed.dev'
    if advapi32.CredReadW(target, CRED_TYPE_GENERIC, 0, ctypes.byref(cred_ptr)):
        cred = cred_ptr.contents
        blob = bytes(cred.CredentialBlob[i] for i in range(cred.CredentialBlobSize))
        token_json = blob.decode('utf-8')
        return cred.UserName, token_json
    raise RuntimeError("Tak jumpa Zed credential dalam Windows Credential Manager")

# ── Baca credential ───────────────────────────────────────────────────────────
user_id, token_json = get_zed_credential()
print(f"[*] User ID : {user_id}")
print(f"[*] Token   : {token_json}\n")

# ── Baca system_id dari Zed global DB ────────────────────────────────────────
import sqlite3
try:
    conn = sqlite3.connect(r'C:\Users\Riko\AppData\Local\Zed\db\0-global\db.sqlite')
    cur = conn.cursor()
    cur.execute("SELECT value FROM kv_store WHERE key='system_id'")
    row = cur.fetchone()
    system_id = row[0] if row else "0c88ed23-0dec-4bc6-a51d-bf7e4e5b6b45"
    conn.close()
except:
    system_id = "0c88ed23-0dec-4bc6-a51d-bf7e4e5b6b45"

print(f"[*] System ID: {system_id}\n")

# ── Request ───────────────────────────────────────────────────────────────────
url = "https://cloud.zed.dev/client/llm_tokens"

headers = {
    "x-zed-system-id": system_id,
    "Content-Type": "application/json",
    "Authorization": f"{user_id} {token_json}",
    "Accept": "*/*",
    "User-Agent": "Zed/1.0.0+stable.257.5ec84a926ef83865afb92d2a3d1ca3b419572cf9 (windows; x86_64)",
    "Host": "cloud.zed.dev",
}

body = {"organization_id": None}

response = requests.post(url, headers=headers, json=body)

print(f"Status Code : {response.status_code}")
print(f"Response    :")
try:
    print(json.dumps(response.json(), indent=2))
except:
    print(response.text)
