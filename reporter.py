import os
import json
import requests
import gspread
from google.oauth2.service_account import Credentials

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets.readonly",
    "https://www.googleapis.com/auth/drive.readonly",
]

def get_sheet_client():
    creds = Credentials.from_service_account_file("service_account.json", scopes=SCOPES)
    gc = gspread.authorize(creds)
    return gc

def build_report_text():
    sheet_id = os.environ["SHEET_ID"]
    gc = get_sheet_client()
    sh = gc.open_by_key(sheet_id)

    # Ambil range spesifik
    ws = sh.worksheet("web")
    # gspread pakai A1 notation
    values = ws.get("N149:K162")  # atau ws.get("K149:N162") tergantung posisi data

    if not values:
        raise RuntimeError("Range web!N149:K162 kosong")

    # Susun teks laporan dari range
    lines = []
    for row in values:
        # buang baris yang seluruhnya kosong
        if not any(cell.strip() for cell in row if isinstance(cell, str)):
            continue
        # gabungkan kolom dengan pemisah tab atau " | "
        line = " | ".join(str(c) for c in row)
        lines.append(line)

    if not lines:
        raise RuntimeError("Tidak ada baris non-kosong di range laporan")

    report_text = "Laporan Harian\n" + "\n".join(lines)
    return report_text

def send_whatsapp_ultramsg(message: str):
    instance_id = os.environ["ULTRA_INSTANCE_ID"]
    token = os.environ["ULTRA_TOKEN"]
    group_id = os.environ["ULTRA_GROUP_ID"]

    url = f"https://api.ultramsg.com/{instance_id}/messages/chat"
    payload = {
        "token": token,
        "to": group_id,
        "body": message,
        "priority": 10,
        "referenceId": ""
    }

    headers = {
        "Content-Type": "application/x-www-form-urlencoded"
    }

    resp = requests.post(url, data=payload, headers=headers, timeout=30)
    try:
        data = resp.json()
    except json.JSONDecodeError:
        raise RuntimeError(f"Ultramsg response bukan JSON: {resp.status_code} {resp.text}")

    if resp.status_code != 200 or not data.get("sent", True):
        raise RuntimeError(f"Gagal kirim WA: {resp.status_code} {data}")
    return data

def main():
    report_text = build_report_text()
    send_whatsapp_ultramsg(report_text)

if __name__ == "__main__":
    main()
