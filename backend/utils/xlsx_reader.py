"""Lector minimo de .xlsx (solo libreria estandar: zipfile + xml). Lee la PRIMERA hoja del libro.
Devuelve filas como listas (la posicion i es la fila Excel i+1; filas ausentes = []); celdas vacias = None; numeros como int/float; texto como str."""
import re
import zipfile
import io
import xml.etree.ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "pr": "http://schemas.openxmlformats.org/package/2006/relationships"}


class XlsxError(Exception):
    pass


def _col_index(ref):
    letters = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def _text(si):
    return "".join(t.text or "" for t in si.iter("{%s}t" % NS["m"]))


def _first_sheet_path(z):
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    sheet = wb.find("m:sheets/m:sheet", NS)
    if sheet is None:
        raise XlsxError("El libro no tiene hojas")
    rid = sheet.get("{%s}id" % NS["r"])
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    for rel in rels.findall("pr:Relationship", NS):
        if rel.get("Id") == rid:
            target = rel.get("Target").lstrip("/")
            return target if target.startswith("xl/") else "xl/" + target
    raise XlsxError("No se encontro la hoja del libro")


def read_rows(data):
    """bytes de un .xlsx -> lista de filas (listas). Lanza XlsxError si no es un xlsx legible."""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            shared = [_text(si) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS)]
        sheet = ET.fromstring(z.read(_first_sheet_path(z)))
    except (zipfile.BadZipFile, KeyError, ET.ParseError) as exc:
        raise XlsxError("El archivo no es un Excel .xlsx valido (%s)" % exc.__class__.__name__)
    rows = []
    for row in sheet.iter("{%s}row" % NS["m"]):
        rows.extend([[]] * (int(row.get("r", len(rows) + 1)) - 1 - len(rows)))  # conserva el numero real de fila
        values = []
        for c in row.findall("m:c", NS):
            idx = _col_index(c.get("r"))
            values.extend([None] * (idx + 1 - len(values)))
            t = c.get("t")
            v = c.find("m:v", NS)
            if t == "inlineStr":
                val = _text(c.find("m:is", NS))
            elif v is None or v.text is None:
                val = None
            elif t == "s":
                val = shared[int(v.text)]
            elif t in ("str", "e"):
                val = v.text
            elif t == "b":
                val = v.text == "1"
            else:
                val = int(v.text) if re.fullmatch(r"-?\d+", v.text) else float(v.text)
            values[idx] = val
        rows.append(values)
    return rows
