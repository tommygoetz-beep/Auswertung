import io
import re
from datetime import datetime

import pdfplumber
import requests
import pandas as pd

from config import (
    CLIENT_ID, CLIENT_SECRET, TENANT_ID,
    SITE, INPUT_FOLDER, EXCEL_FILE,
)


def get_token():
    url = f"https://login.microsoftonline.com/{TENANT_ID}/oauth2/v2.0/token"
    data = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "scope": "https://graph.microsoft.com/.default",
        "grant_type": "client_credentials",
    }
    return requests.post(url, data=data).json()["access_token"]


def get_files(token):
    url = (
        f"https://graph.microsoft.com/v1.0/sites/{SITE}:/sites/root:"
        f"/drive/root:{INPUT_FOLDER}:/children"
    )
    return requests.get(url, headers={"Authorization": f"Bearer {token}"}).json()["value"]


def read_pdf_bytes(content: bytes) -> str:
    text = ""
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                text += t
    return text


def find(pattern: str, text: str) -> str:
    m = re.search(pattern, text, re.MULTILINE)
    return m.group(1).strip() if m else ""


def extract(text: str) -> dict:
    data = {}

    # Identifikation
    data["Gutachten-Nr."] = find(r"(BNHa\d+)", text)
    data["Rechnungs-Nr."] = find(r"Rechnungsnummer:\s*(\d+)", text)

    # Basis
    data["Datum"] = find(r"Rechnungsdatum:\s*([\d\.]+)", text)
    if not data["Datum"]:
        data["Datum"] = find(r"Rostock,\s*([\d\.]+)", text)

    data["Sachverständiger"] = find(r"Sachverständiger\s*([A-Za-z\s]+)", text)
    data["Kunde / Vermittler"] = find(r"Anspruchsteller\s*([A-Za-z\s]+)", text)
    data["Kennzeichen"] = find(r"Amtliches Kennzeichen\s*([\w\- ]+)", text)

    # Beträge
    data["Umsatz € (Netto)"] = find(r"Rechnungsnettobetrag EUR\s*([\d,\.]+)", text)
    data["Fremdrechnungen gesamt €"] = find(r"Fremdrechnung EUR\s*([\d,\.]+)", text)
    data["Ersatzteile € (Netto)"] = find(r"Ersatzteile\s*([\d,\.]+)\s*€", text)
    data["Lohnkosten € (Netto)"] = find(r"Lohnkosten\s*([\d,\.]+)\s*€", text)
    data["Lackierung € (Netto)"] = find(r"Lackierung\s*([\d,\.]+)\s*€", text)
    data["Nebenkosten € (Netto)"] = find(r"Nebenkosten\s*([\d,\.]+)\s*€", text)

    # Flags
    data["Fehlerspeicher auslesen"] = "Ja" if "Fehlerspeicher" in text else "Nein"
    data["Lackschichtdickenmessung"] = "Ja" if "Lackschicht" in text else "Nein"
    data["Plausibilitätsprüfung Laufleistung"] = "Ja" if "Laufleistung" in text else "Nein"
    data["Zerlegung"] = "Ja" if "Zerlegung" in text else "Nein"

    data["Gutachtenart"] = "Haftpflicht"
    data["Anlagedatum"] = datetime.now().strftime("%d.%m.%Y")

    return data


def main():
    token = get_token()
    files = get_files(token)

    pdf_map: dict[str, str] = {}

    for f in files:
        if ".pdf" not in f["name"].lower():
            continue

        content = requests.get(f["@microsoft.graph.downloadUrl"]).content
        text = read_pdf_bytes(content)

        key = find(r"(BNHa\d+)", text) or find(r"Rechnungsnummer:\s*(\d+)", text)
        if not key:
            print(f"⚠️  Kein Schlüssel gefunden in: {f['name']}")
            continue

        pdf_map[key] = pdf_map.get(key, "") + text

    try:
        df = pd.read_excel(EXCEL_FILE)
    except FileNotFoundError:
        df = pd.DataFrame()

    for key, text in pdf_map.items():
        data = extract(text)

        if "Rechnungs-Nr." in df.columns and data["Rechnungs-Nr."] in df["Rechnungs-Nr."].astype(str).values:
            print(f"⚠️  Bereits vorhanden: {data['Rechnungs-Nr.']}")
            continue

        df = pd.concat([df, pd.DataFrame([data])], ignore_index=True)

    df.to_excel(EXCEL_FILE, index=False)
    print("✅ Fertig")


if __name__ == "__main__":
    main()
