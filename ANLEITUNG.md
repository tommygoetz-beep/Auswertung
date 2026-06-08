# Auswertung – Einrichtung & Nutzung

## 1. Dateien herunterladen

Lade dir das Repository herunter (oder klone es per Git):

```
git clone https://github.com/tommygoetz-beep/auswertung.git
cd auswertung
```

Oder einfach als ZIP von GitHub herunterladen und entpacken.

---

## 2. Python-Pakete installieren

Einmalig im Projektordner ausführen:

```
pip install -r requirements.txt
```

---

## 3. Zugangsdaten eintragen

1. Die Datei `config.example.py` kopieren und umbenennen zu `config.py`
2. `config.py` mit einem Texteditor öffnen
3. Die vier Werte eintragen:

```python
CLIENT_ID     = "..."   # Azure App-Registrierung → Anwendungs-ID
CLIENT_SECRET = "..."   # Azure App-Registrierung → Geheimer Clientschlüssel
TENANT_ID     = "..."   # Azure → Verzeichnis-ID (Mandant)
```

`SITE`, `INPUT_FOLDER`, `ARCHIVE_FOLDER` und `EXCEL_FILE` sind bereits vorausgefüllt – nur ändern, falls nötig.

---

## 4. Skript ausführen

```
python main.py
```

Die fertige **Auswertung.xlsx** liegt danach im selben Ordner.

---

## Wo finde ich CLIENT_ID, CLIENT_SECRET und TENANT_ID?

1. Öffne das **Azure Portal**: https://portal.azure.com
2. Gehe zu **„App-Registrierungen"**
3. Wähle deine App (oder lege eine neue an)
4. **CLIENT_ID** → „Anwendungs-ID (Client)"
5. **TENANT_ID** → „Verzeichnis-ID (Mandant)"
6. **CLIENT_SECRET** → Menü „Zertifikate & Geheimnisse" → neues Geheimnis erstellen

---

## Häufige Fehler

| Fehlermeldung | Lösung |
|---|---|
| `ModuleNotFoundError` | `pip install -r requirements.txt` erneut ausführen |
| `KeyError: 'access_token'` | CLIENT_ID, SECRET oder TENANT_ID falsch |
| `KeyError: 'value'` | INPUT_FOLDER-Pfad prüfen – Ordner muss existieren |
| `FileNotFoundError: config.py` | `config.example.py` zu `config.py` umbenennen |
