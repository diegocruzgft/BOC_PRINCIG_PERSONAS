"""Nombres de objetos SQL del estandar MPP (esquema de datos ADMMPP; programas ADMMPP_PR; maximo 30 caracteres).
Regla de acortado (estandar): si el nombre supera 30, se quitan vocales de derecha a izquierda de la palabra mas larga (la
primera letra de cada palabra se conserva), hasta que quepa. Para etiquetas de restricciones (FK/CK) que aun asi no caben se
usan las iniciales de la etiqueta. Los nombres de tabla, vista y SP_MERGE de cada parametro NO se acortan (caben por eleccion de
<PARAM>, ver docs/CAMBIOS_POR_CAPA_OLA2.md)."""
VOWELS = "AEIOU"
MAX = 30


def drop_vowels(words, fits):
    """words: lista de palabras (mayusculas). Quita vocales de derecha a izquierda de la palabra mas larga hasta fits(words).
    -> lista de palabras o None si ya no quedan vocales que quitar."""
    words = list(words)
    while not fits(words):
        cand = [(len(w), i) for i, w in enumerate(words) if any(c in VOWELS for c in w[1:])]
        if not cand:
            return None
        m = max(n for n, _ in cand)
        i = max(i for n, i in cand if n == m)  # empate: la palabra mas a la derecha
        w = words[i]
        j = max(k for k, c in enumerate(w) if k > 0 and c in VOWELS)
        words[i] = w[:j] + w[j + 1:]
    return words


def reject_sp(param):
    """SP_MERGE_VIV_RECHAZ_<PARAM> (patron del piloto) si cabe en 30; si no, SP_RCHZ_VIV_<PARAM> (RECHAZO -> RCHZ y sin MERGE:
    solo inserta una fila de auditoria)."""
    for head in ("SP_MERGE_VIV_RECHAZ_", "SP_RCHZ_VIV_"):
        if len(head + param) <= MAX:
            return head + param
    raise ValueError("no cabe: " + param)


def audit_table(param):
    """ADMMPP.TBL_VIV_AUDITORIA_<PARAM> (patron del piloto) si cabe en 30; si no, TBL_VIV_AUD_<PARAM>."""
    for head in ("TBL_VIV_AUDITORIA_", "TBL_VIV_AUD_"):
        if len(head + param) <= MAX:
            return "ADMMPP." + head + param
    raise ValueError("no cabe: " + param)


def constraint(kind, param, tag=None, aud=False):
    """PK_VIV_<PARAM>, FK/CK_VIV_<PARAM>_<TAG> y los de auditoria PK_VIV_AUD_<PARAM>, CK_VIV_AUD_<PARAM>[_<TAG>].
    Si la etiqueta no cabe: vocales de la etiqueta (derecha a izquierda), luego iniciales; para auditoria, sin etiqueta."""
    head = "%s_VIV_%s" % (kind, "AUD_" + param if aud else param)
    if tag is None:
        cands = [head]
    else:
        words = tag.split("_")
        shrunk = drop_vowels(words, lambda ws: len(head + "_" + "_".join(ws)) <= MAX)
        cands = [head + "_" + tag] + ([head + "_" + "_".join(shrunk)] if shrunk else []) + [head + "_" + "".join(w[0] for w in words)]
        if aud:
            cands = [head + "_" + tag, head]
    for c in cands:
        if len(c) <= MAX:
            return c
    raise ValueError("no cabe: " + head)
