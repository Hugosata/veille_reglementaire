#!/usr/bin/env python3
"""Extrait les textes de la veille Yannick Vigneron Management (YVM) applicables à la SATA.

Entrée : le résultat de l'outil Dropbox « fetch » sur le fichier
« /SATA oct 2015/Personnalisable/Liste des textes QSE SATA.xls »
(id:MKnFBqNsCY0AAAAAAAABAg) : soit le JSON complet renvoyé par l'outil
(objet avec une clé "text"), soit le texte brut seul.

Sortie : un JSON avec, pour chaque texte marqué « Applicable » dans le fichier,
les colonnes de l'onglet « Textes applicables (YVM) » du registre, dans l'ordre A→Q :
Réf. YVM, Thème, Niveau 1, Niveau 2, Type de texte, Référence, Version du texte,
Intitulé, Résumé, Processus concerné, Façon dont l'exigence s'applique,
Résultat évaluation, Dernière évaluation, Évalué par, Commentaires évaluation,
Ajout / modif YVM, Commentaire YVM.

Usage : python3 scripts/yvm_parse.py --in fetch_result.txt --out /tmp/yvm_rows.json
"""
import argparse
import json
import re

SHEETS = ["Qualité", "Sécurité", "Environnement", "Sécurité + Environnement"]
APP = {"Applicable (conformité à définir)", "Pour information", "Non applicable", "A définir"}
ORDER = {s: i for i, s in enumerate(SHEETS)}


def load_text(path):
    raw = open(path, encoding="utf-8").read()
    try:
        obj = json.loads(raw)
        if isinstance(obj, dict) and "text" in obj:
            return obj["text"]
    except ValueError:
        pass
    return raw


def clean(s):
    return re.split(r"\n*&R&\d|\n\nEn \d exemplaires", s or "")[0].strip()


def sheet_bounds(t):
    starts = []
    for name in SHEETS:
        m = re.search(r"\n" + re.escape(name) + r"\n\t", t)
        if m:
            starts.append((m.start(), name))
    starts.sort()
    end_m = re.search(r"\n(Spécifiques|Dernières mises à jour)\n", t)
    end = end_m.start() if end_m else len(t)
    out = []
    for i, (s, name) in enumerate(starts):
        e = starts[i + 1][0] if i + 1 < len(starts) else end
        out.append((name, t[s:max(e, s)]))
    return out


def date_ddmmyy(s):
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", (s or "").strip())
    if not m:
        return s or None
    d, mth, y = map(int, m.groups())
    if y < 100:
        y += 2000
    if not (1 <= mth <= 12 and 1 <= d <= 31):
        return s
    return f"{y:04d}-{mth:02d}-{d:02d}"


def parse(t):
    rows = []
    for name, seg in sheet_bounds(t):
        parts = re.split(r"\n\t(\d\d \d\d \d\d \d\d \d\d)\t", seg)
        for i in range(1, len(parts), 2):
            f = [clean(x) for x in parts[i + 1].split("\t")]
            idx = [k for k, x in enumerate(f) if x in APP]
            if not idx:
                continue
            a = idx[0]
            if not f[a].startswith("Applicable"):
                continue
            g = lambda k: f[k] if 0 <= k < len(f) else ""
            rows.append({
                "ref": "YVM " + parts[i], "theme": name, "n1": g(5), "n2": g(6),
                "type": g(7), "reference": g(8), "version": g(9), "intitule": g(10),
                "resume": g(11), "processus": g(a + 1), "facon": g(a + 3),
                "resultat": g(a + 6) or "À évaluer", "date_eval": date_ddmmyy(g(a + 4)),
                "par": g(a + 5), "comm_eval": g(a + 7), "ajout": date_ddmmyy(g(0)),
                "comm_yvm": g(1),
            })
    rows.sort(key=lambda r: (ORDER[r["theme"]], r["n1"], r["n2"]))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = parse(load_text(a.inp))
    json.dump(rows, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(rows)} textes applicables extraits -> {a.out}")


if __name__ == "__main__":
    main()
