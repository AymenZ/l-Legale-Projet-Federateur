"""Appel du LLM (Ollama, local) avec sortie JSON contrainte par une grille de raisonnement."""
import ollama

from app.config import settings
from app.schemas import LLMClauseOutput

# v3 : grille de raisonnement (règle -> valeur -> comparaison) avant l'explication ; verdict déduit
#      par le code ; plus de citation forcée ; articles complets et chemin de section dans le prompt.
PROMPT_VERSION = "v3"

SYSTEM_PROMPT = (
    "Tu es un assistant juridique spécialisé en droit du travail français. On te donne UNE clause d'un "
    "contrat de travail et des extraits d'articles du Code du travail en vigueur. Tu raisonnes UNIQUEMENT "
    "à partir de ces extraits, et tu remplis les champs du JSON dans l'ordre :\n"
    "1. articles_applicables : les références des extraits qui fixent une règle s'appliquant directement à "
    "cette clause. Un extrait qui traite d'un autre sujet, d'un autre type de contrat ou d'une autre "
    "personne ne s'applique pas. Liste vide si aucun extrait ne s'applique.\n"
    "2. citation_regle : recopie MOT POUR MOT, sans reformuler, la phrase de l'extrait applicable qui "
    "énonce la règle. Chaîne vide si aucun extrait ne s'applique.\n"
    "3. valeur_clause : ce que la clause prévoit sur ce point (durée, montant, nombre, condition), ou "
    "« non précisé » si la clause ne l'indique pas ou laisse un champ à compléter.\n"
    "4. comparaison :\n"
    "   - respecte : la clause respecte la règle citée ;\n"
    "   - contredit : la clause viole la règle citée ;\n"
    "   - non_precise : une règle s'applique mais la clause ne donne pas l'information pour conclure ;\n"
    "   - aucune_regle : aucun extrait ne fixe de règle pour cette clause. C'est une réponse correcte et "
    "fréquente : n'utilise jamais un extrait hors sujet pour conclure.\n"
    "   Principe de faveur : une clause plus favorable au salarié que le minimum légal respecte la règle.\n"
    "5. risk_level : faible = conforme ou sans enjeu ; moyen = doute, ou information importante "
    "manquante ; eleve = violation claire pouvant rendre la clause nulle ou entraîner une requalification.\n"
    "6. explanation : une ou deux phrases claires en français, cohérentes avec la comparaison. Ne cite "
    "que des articles listés dans articles_applicables.\n"
    "7. suggested_correction : une correction courte seulement si la comparaison est contredit, sinon null.\n"
    "N'invente jamais d'article ni de règle."
)


def _short_section(section: str | None) -> str:
    """Les deux niveaux les plus précis du chemin de section (ex. « Chapitre Ier … > Section 4 … »)."""
    if not section:
        return ""
    levels = [lvl.strip() for lvl in section.split(">") if lvl.strip() and lvl.strip() != "…"]
    return " > ".join(levels[-2:])


def build_user_prompt(clause_title: str, clause_text: str, passages, mode: str) -> str:
    extraits = "\n\n".join(
        f"[{p.article_ref}] (section : {_short_section(p.section)})\n{p.text_for_llm}" for p in passages
    )
    style = "Explique simplement, sans jargon." if mode == "client" else "Sois précis et technique."
    return (
        f"CLAUSE ({clause_title or 'sans titre'}) :\n{clause_text}\n\n"
        f"EXTRAITS DU CODE DU TRAVAIL :\n{extraits}\n\n{style}"
    )


def _options(num_predict: int) -> dict:
    # num_ctx identique partout : le changer recharge le modèle.
    return {"temperature": 0, "num_ctx": settings.llm_num_ctx, "num_predict": num_predict}


_client = None


def _get_client() -> ollama.Client:
    global _client
    if _client is None:
        _client = ollama.Client(host=settings.ollama_host, timeout=settings.llm_timeout_s)
    return _client


def _schema_for(passages) -> dict:
    """Schéma JSON imposé au LLM pour cette clause : articles_applicables ne peut contenir QUE des
    références récupérées (enum). Un article inventé est donc impossible à générer dans ce champ."""
    schema = LLMClauseOutput.model_json_schema()
    schema["properties"]["articles_applicables"]["items"] = {
        "type": "string",
        "enum": [p.article_ref for p in passages],
    }
    return schema


def judge_clause(clause_title: str, clause_text: str, passages, mode: str) -> LLMClauseOutput:
    """Lève une exception en cas d'indisponibilité d'Ollama ou de JSON invalide."""
    response = _get_client().chat(
        model=settings.llm_model_name,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(clause_title, clause_text, passages, mode)},
        ],
        format=_schema_for(passages),
        options=_options(900),
        keep_alive="30m",
    )
    return LLMClauseOutput.model_validate_json(response.message.content)


def warm_up() -> None:
    """Charge le modèle en mémoire GPU (jusqu'à ~1 min à froid) et fait un premier appel complet,
    avec le même prompt système et le même contexte que les vraies analyses. Hors mesure de latence."""
    ollama.Client(host=settings.ollama_host, timeout=300).chat(
        model=settings.llm_model_name,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "CLAUSE (test) :\nPréchauffage.\n\nEXTRAITS DU CODE DU TRAVAIL :\n[L1] Test."},
        ],
        format=LLMClauseOutput.model_json_schema(),
        options=_options(60),
        keep_alive="30m",
    )
