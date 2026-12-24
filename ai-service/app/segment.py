"""Segmentation d'un contrat en clauses."""
import re
from dataclasses import dataclass

# « Article 5 : Période d'essai », « Article 6 bis - Durée », « Article 8 – Période d'essai »
ARTICLE_RE = re.compile(r"^\s*Article\s+(\d+(?:\s*(?:bis|ter))?)\s*[:\-–—]\s*(.*)$", re.IGNORECASE | re.MULTILINE)
SIGNATURE_RE = re.compile(r"^\s*Fait\s+à\b", re.IGNORECASE | re.MULTILINE)
MIN_CLAUSE_CHARS = 40  # en caractères : élimine les lignes vides ou résiduelles (aucune clause réelle n'en fait moins)
MAX_CLAUSE_CHARS = 4000  # en caractères : la plus longue clause des modèles testés en fait 2 649 ; protège le contexte du LLM (4 096 tokens)


@dataclass
class Clause:
    clause_id: str
    title: str
    text: str


def segment(contract_text: str) -> list[Clause]:
    sig = SIGNATURE_RE.search(contract_text)
    body = contract_text[: sig.start()] if sig else contract_text

    matches = list(ARTICLE_RE.finditer(body))
    clauses: list[Clause] = []
    if matches:
        for i, m in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
            text = re.sub(r"\s+", " ", body[m.end():end]).strip()
            clauses.append(Clause(f"c{len(clauses) + 1}", f"Article {m.group(1)} : {m.group(2).strip()}", text))
    else:  # pas de numérotation « Article » : on découpe par paragraphes
        for para in re.split(r"\n\s*\n", body):
            text = re.sub(r"\s+", " ", para).strip()
            clauses.append(Clause(f"c{len(clauses) + 1}", "", text))

    kept = [c for c in clauses if len(c.text) >= MIN_CLAUSE_CHARS]
    for idx, c in enumerate(kept, start=1):
        c.clause_id = f"c{idx}"
        c.text = c.text[:MAX_CLAUSE_CHARS]
    return kept


# Catégorie déterminée par mots-clés : plus fiable et plus rapide que de la demander au LLM.
# L'ordre compte : la première catégorie trouvée dans le titre (puis dans le texte) l'emporte.
CATEGORY_KEYWORDS = [
    ("periode_essai", ["période d'essai", "periode d'essai", "période d’essai"]),
    ("non_concurrence", ["non-concurrence", "non concurrence", "concurrence"]),
    ("confidentialite", ["confidentialité", "secret professionnel", "données personnelles"]),
    ("mobilite", ["mobilité"]),
    ("conges_payes", ["congés payés", "congé"]),
    ("remuneration", ["rémunération", "salaire"]),
    ("duree_travail", ["durée du travail", "durée hebdomadaire", "temps partiel", "horaire", "heures"]),
    ("protection_sociale", ["sécurité sociale", "retraite", "prévoyance", "mutuelle"]),
    ("convention_collective", ["convention collective"]),
    ("rupture", ["rupture", "licenciement", "démission", "préavis", "fin de contrat"]),
    ("lieu_travail", ["lieu de travail"]),
    ("duree_contrat", ["durée du contrat", "terme", "date d'embauche", "date d’embauche", "renouvellement", "motif de recours"]),
    ("objet_fonctions", ["objet du contrat", "fonctions", "qualification", "engagement"]),
]


def guess_category(clause: Clause) -> str:
    for haystack in (clause.title.lower(), clause.text.lower()):
        for category, words in CATEGORY_KEYWORDS:
            if any(w in haystack for w in words):
                return category
    return "autre"
