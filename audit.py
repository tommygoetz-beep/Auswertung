import io
import re
from datetime import datetime

import pdfplumber
from fpdf import FPDF

# ============================================================
# KONFIGURATION
# ============================================================

PDF_PFAD    = r"C:\Users\t.goetz\Desktop\Test KI\ga_BNHa0626055.pdf"
OUTPUT_PFAD = r"C:\Users\t.goetz\Desktop\Test KI\Audit_Pruefbericht.pdf"

# ============================================================
# HILFSFUNKTIONEN
# ============================================================

def read_pdf(path: str) -> str:
    text = ""
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                text += t + "\n"
    return text


def find(pattern: str, text: str) -> str:
    m = re.search(pattern, text, re.MULTILINE | re.IGNORECASE)
    if not m:
        return ""
    return (m.group(2) if m.lastindex and m.lastindex >= 2 else m.group(1)).strip()


def to_float(s: str) -> float:
    if not s:
        return 0.0
    try:
        return float(s.replace(".", "").replace(",", "."))
    except ValueError:
        return 0.0


def fmt_eur(s: str) -> str:
    return f"{s} €" if s else "—"


# ============================================================
# EXTRAKTION AUS GUTACHTEN
# ============================================================

def extract(text: str) -> dict:
    d = {}

    d["Gutachten-Nr."]               = find(r"(BNHa\d+)", text) or find(r"Gutachten[- ]?Nr\.?\s*[:\-]?\s*([\w\/\-]+)", text)
    d["Sachverständiger"]            = find(r"Sachverst[äa]ndiger\s*[:\-]?\s*([A-Za-zäöüÄÖÜß\s\.]+)", text)
    d["Fahrzeug / Modell"]           = find(r"(Fahrzeug|Marke\s*/\s*Typ)\s*[:\-]?\s*([^\n]+)", text)
    d["EZ"]                          = find(r"(Erstzulassung|EZ)\s*[:\-]?\s*([\d\.]+)", text)
    d["Kennzeichen"]                 = find(r"(Amtliches Kennzeichen|Kennzeichen)\s*[:\-]?\s*([\w\-\s]+)", text)
    d["Schadenart"]                  = find(r"(Schadenart|Art des Schadens)\s*[:\-]?\s*([^\n]+)", text)
    d["Gutachtenart"]                = "Haftpflicht"

    d["Reparaturkosten brutto"]      = find(r"Reparaturkosten\s*(?:brutto)?\s*[:\-]?\s*([\d\.,]+)", text)
    d["WBW laut Gutachten"]          = find(r"Wiederbeschaffungswert\s*[:\-]?\s*([\d\.,]+)", text) \
                                       or find(r"\bWBW\b\s*[:\-]?\s*([\d\.,]+)", text)
    d["WBW Text"]                    = find(r"Wiederbeschaffungswert\s*[:\-]?\s*([a-zA-ZäöüÄÖÜß\s]+)", text) \
                                       if not d["WBW laut Gutachten"] else ""
    d["Restwert"]                    = find(r"Restwert\s*[:\-]?\s*([\d\.,]+)", text)
    d["Wertminderung laut Gutachten"]= find(r"(?:merkantile\s+)?Wertminderung\s*[:\-]?\s*([\d\.,]+)", text)

    return d


# ============================================================
# PDF REPORT
# ============================================================

STATUS_COLORS = {
    "✓": (0, 140, 0),
    "✕": (190, 0, 0),
    "!": (200, 120, 0),
    "—": (100, 100, 100),
}


class AuditPDF(FPDF):

    def header(self):
        self.set_fill_color(20, 50, 110)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 14)
        self.cell(0, 13, "  AUDIT PRÜFBERICHT  –  KFZ GUTACHTEN", fill=True,
                  new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "", 8)
        self.set_fill_color(240, 243, 250)
        self.cell(0, 6, f"  Erstellt: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
                  fill=True, new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)
        self.ln(3)

    def footer(self):
        self.set_y(-13)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150)
        self.cell(0, 8, f"Seite {self.page_no()} | Vertraulich – nur für internen Gebrauch",
                  align="C")

    def section(self, title: str):
        self.ln(3)
        self.set_font("Helvetica", "B", 10)
        self.set_fill_color(210, 220, 240)
        self.set_text_color(20, 50, 110)
        self.cell(0, 8, f"  {title}", fill=True, new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)
        self.ln(1)

    def data_row(self, label: str, value: str, status: str = ""):
        self.set_font("Helvetica", "", 9)
        w_label  = 75
        w_value  = 95
        w_status = 20
        h = 7

        # Hintergrund abwechselnd
        fill = self._row_toggle
        self._row_toggle = not self._row_toggle
        bg = (250, 250, 252) if fill else (255, 255, 255)
        self.set_fill_color(*bg)

        self.cell(w_label,  h, f"  {label}", border="B", fill=True)
        self.cell(w_value,  h, f"  {value if value else '—'}", border="B", fill=True)

        if status:
            col = STATUS_COLORS.get(status, (0, 0, 0))
            self.set_text_color(*col)
            self.set_font("Helvetica", "B", 11)
            self.cell(w_status, h, status, border="B", fill=True, align="C")
            self.set_text_color(0, 0, 0)

        self.ln()

    def note_row(self, text: str):
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 100, 100)
        self.cell(0, 5, f"     ↳ {text}", new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)
        self.ln(1)


def generate_report(data: dict, auditor: dict, output: str):

    rk       = to_float(data["Reparaturkosten brutto"])
    wbw_gut  = to_float(data["WBW laut Gutachten"])
    wbw_aud  = to_float(auditor["wbw_auditor"])
    wm_gut   = to_float(data["Wertminderung laut Gutachten"])
    wm_aud   = to_float(auditor["wm_auditor"])
    restwert = to_float(data["Restwert"])

    # Schadenquote auf Basis Auditor-WBW
    sq = round((rk / wbw_aud) * 100, 1) if wbw_aud else None

    # WBW Abweichung
    wbw_abw = round(((wbw_aud - wbw_gut) / wbw_aud) * 100, 1) if wbw_aud and wbw_gut else None

    # WM Abweichung
    wm_abw = round(((wm_aud - wm_gut) / wm_aud) * 100, 1) if wm_aud and wm_gut else None

    # 70%-Regel
    regel_70 = None
    if sq is not None:
        regel_70 = sq >= 70

    # ===== PRÜFBEWERTUNGEN =====
    def wbw_status():
        if not wbw_gut and not data["WBW Text"]:
            return "✕", "Kein WBW angegeben"
        if data["WBW Text"] and not wbw_gut:
            return "✓", f"Textangabe zulässig: \"{data['WBW Text']}\""
        if wbw_abw is not None and abs(wbw_abw) > 15:
            return "!", f"Abweichung {wbw_abw}% – Plausibilität fraglich"
        return "✓", "WBW plausibel"

    def regel70_status():
        if sq is None:
            return "!", "Keine Berechnung möglich"
        if regel_70:
            return "✕", f"Totalschadenbereich: {sq}% ≥ 70%"
        return "✓", f"Unterhalb 70%-Grenze: {sq}%"

    def restwert_status():
        if not data["Restwert"]:
            return "!", "Kein Restwert angegeben – Begründung prüfen"
        return "✓", fmt_eur(data["Restwert"])

    def kalkulation_status():
        return auditor.get("kalk_status", "!"), auditor.get("kalk_kommentar", "Manuell prüfen")

    def seite_status():
        return auditor.get("seite_status", "!"), auditor.get("seite_kommentar", "Manuell prüfen")

    def wm_status():
        if not wm_gut:
            return "!", "Keine Wertminderung im Gutachten"
        if wm_abw is not None and abs(wm_abw) > 20:
            return "!", f"Abweichung {wm_abw}% – Begründung erforderlich"
        return "✓", "Wertminderung plausibel"

    # ===== PDF AUFBAU =====
    pdf = AuditPDF()
    pdf._row_toggle = False
    pdf.set_margins(15, 20, 15)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # ----- 1. Kopfbereich -----
    pdf.section("1.  FAHRZEUG & GUTACHTENDATEN")
    pdf.data_row("Gutachten-Nr.",      data["Gutachten-Nr."])
    pdf.data_row("Sachverständiger",   data["Sachverständiger"])
    pdf.data_row("Fahrzeug / Modell",  data["Fahrzeug / Modell"])
    pdf.data_row("Erstzulassung (EZ)", data["EZ"])
    pdf.data_row("Kennzeichen",        data["Kennzeichen"])
    pdf.data_row("Schadenart",         data["Schadenart"])
    pdf.data_row("Gutachtenart",       data["Gutachtenart"])

    # ----- 2. Kosten -----
    pdf.section("2.  KOSTEN & GRUNDDATEN")
    pdf.data_row("Reparaturkosten (brutto)",    fmt_eur(data["Reparaturkosten brutto"]))
    pdf.data_row("WBW laut Gutachten",
                 fmt_eur(data["WBW laut Gutachten"]) if data["WBW laut Gutachten"]
                 else data["WBW Text"] or "—")
    pdf.data_row("Restwert laut Gutachten",     fmt_eur(data["Restwert"]))
    pdf.data_row("Schadenquote RK/WBW (Auditor)",
                 f"{sq} %" if sq is not None else "—")
    pdf.data_row("Wertminderung laut Gutachten", fmt_eur(data["Wertminderung laut Gutachten"]))

    # ----- 3. Auditor Ermittlungen -----
    pdf.section("3.  AUDITOR ERMITTLUNGEN")

    pdf.data_row("WBW laut Gutachten",           fmt_eur(data["WBW laut Gutachten"]))
    pdf.data_row("WBW laut Auditor (Markt)",     fmt_eur(auditor["wbw_auditor"]))
    pdf.data_row("Abweichung WBW",
                 f"{wbw_abw:+.1f} %" if wbw_abw is not None else "—")
    if auditor.get("wbw_quellen"):
        pdf.note_row(f"Quellen: {auditor['wbw_quellen']}")

    pdf.ln(2)
    pdf.data_row("Wertminderung laut Gutachten", fmt_eur(data["Wertminderung laut Gutachten"]))
    pdf.data_row("Wertminderung laut Auditor",   fmt_eur(auditor["wm_auditor"]))
    pdf.data_row("Abweichung Wertminderung",
                 f"{wm_abw:+.1f} %" if wm_abw is not None else "—")
    if auditor.get("wm_begruendung"):
        pdf.note_row(auditor["wm_begruendung"])

    # ----- 4. Prüfbereiche -----
    pdf.section("4.  PRÜFBEREICHE")

    s, k = wbw_status()
    pdf.data_row("WBW Prüfung (Methodik & Marktdaten)", k, s)

    s, k = regel70_status()
    pdf.data_row("70%-Regel (Totalschadenschwelle)", k, s)

    s, k = restwert_status()
    pdf.data_row("Restwert (OEM & Rechtsprechung)", k, s)

    s, k = kalkulation_status()
    pdf.data_row("Kalkulation / Bilder (AW, Lohn, Lack, Teile)", k, s)

    s, k = seite_status()
    pdf.data_row("Rechts/Links-Prüfung (Seitenkongruenz)", k, s)

    s, k = wm_status()
    pdf.data_row("Wertminderung (Gutachten vs. Auditor)", k, s)

    # ----- 5. Legende -----
    pdf.ln(5)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(100)
    pdf.cell(0, 5, "Legende:  ✓ = in Ordnung     ✕ = Mangel     ! = Hinweis / Prüfbedarf",
             new_x="LMARGIN", new_y="NEXT")

    pdf.output(output)
    print(f"\n✅ Bericht gespeichert: {output}")


# ============================================================
# EINGABE AUDITOR-DATEN
# ============================================================

def input_auditor() -> dict:
    print("\n" + "="*55)
    print("  AUDITOR EINGABEN")
    print("="*55)
    print("  (Leer lassen = keine Angabe)\n")

    def ask(prompt):
        return input(f"  {prompt}: ").strip()

    return {
        "wbw_auditor":      ask("WBW Auditor (Marktvergleich) in €"),
        "wbw_quellen":      ask("WBW Quellen (z.B. mobile.de, autoscout24)"),
        "wm_auditor":       ask("Wertminderung Auditor in €"),
        "wm_begruendung":   ask("Begründung Wertminderung Abweichung"),
        "kalk_status":      ask("Kalkulation/Bilder Status [✓/✕/!]") or "!",
        "kalk_kommentar":   ask("Kalkulation Kommentar"),
        "seite_status":     ask("Rechts/Links-Prüfung Status [✓/✕/!]") or "!",
        "seite_kommentar":  ask("Rechts/Links Kommentar"),
    }


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    print(f"\n📄 Lese PDF: {PDF_PFAD}")
    text = read_pdf(PDF_PFAD)

    print("\n===== ROHTEXT (erste 1500 Zeichen) =====")
    print(text[:1500])

    print("\n===== EXTRAHIERTE FELDER =====")
    data = extract(text)
    for k, v in data.items():
        print(f"  {k:<40} {v if v else '--- LEER ---'}")

    auditor = input_auditor()

    generate_report(data, auditor, OUTPUT_PFAD)
