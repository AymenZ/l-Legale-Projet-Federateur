"""Schémas Pydantic stricts : sortie de l'IA (contrat de l'API) et sortie brute du LLM."""
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

Category = Literal[
    "objet_fonctions", "lieu_travail", "duree_contrat", "periode_essai", "duree_travail",
    "remuneration", "conges_payes", "protection_sociale", "convention_collective",
    "rupture", "non_concurrence", "mobilite", "confidentialite", "autre",
]
Status = Literal["conforme", "non_conforme", "a_verifier"]
RiskLevel = Literal["faible", "moyen", "eleve"]
# Résultat de la comparaison faite par le LLM ; le verdict (Status) en est déduit par le code.
Comparison = Literal["respecte", "contredit", "non_precise", "aucune_regle"]

DISCLAIMER = "Information juridique non contractuelle, ne remplace pas l'avis d'un professionnel."


class Source(BaseModel):
    """Article du Code du travail cité, avec le passage réellement récupéré par le retrieval."""
    article_ref: str = Field(min_length=2, max_length=30, description="Ex. L1221-19")
    extract: str = Field(min_length=1, description="Extrait du texte de l'article")
    retrieval_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class ClauseVerdict(BaseModel):
    clause_id: str
    title: Optional[str] = Field(default=None, description="Titre de l'article du contrat")
    text_extract: str = Field(min_length=1, description="Texte de la clause analysée")
    category: Category
    status: Status
    risk_level: RiskLevel
    explanation: str = Field(min_length=5)
    suggested_correction: Optional[str] = None
    # Raisonnement du LLM, écrit AVANT le verdict (grille imposée par le schéma JSON)
    rule_quote: Optional[str] = Field(default=None, description="Règle recopiée mot pour mot depuis l'article")
    clause_value: Optional[str] = Field(default=None, description="Ce que prévoit la clause sur ce point")
    comparison: Optional[Comparison] = Field(default=None, description="Comparaison règle / clause")
    sources: list[Source] = Field(
        default_factory=list, description="Articles qui fondent le verdict (vérifiés : tous issus de la recherche)"
    )
    retrieved_articles: list[Source] = Field(
        default_factory=list, description="Articles consultés : ceux que la recherche a fournis au LLM"
    )
    unverified_mentions: list[str] = Field(
        default_factory=list, description="Articles nommés dans l'explication mais absents des extraits récupérés"
    )

    @model_validator(mode="after")
    def verdict_needs_a_source(self):
        # Jamais de verdict tranché sans fondement : conforme ET non_conforme citent au moins un article
        # (US-04 étendue). Sans source, la clause doit être « a_verifier ».
        if self.status in ("conforme", "non_conforme") and not self.sources:
            raise ValueError(f"un verdict {self.status} doit citer au moins un article")
        return self


class ContractAnalysis(BaseModel):
    mode: Literal["client", "pro"]
    global_risk_level: RiskLevel
    needs_professional: bool
    clauses: list[ClauseVerdict] = Field(min_length=1)
    disclaimer: str = DISCLAIMER
    latency_ms: Optional[int] = Field(default=None, ge=0)
    llm_model: str
    embedding_model: str
    prompt_version: str


class LLMClauseOutput(BaseModel):
    """Grille de raisonnement imposée au LLM pour UNE clause.

    L'ordre des champs est l'ordre de génération (sortie JSON contrainte) : le modèle identifie la
    règle, la recopie, relève la valeur de la clause et compare AVANT d'écrire son explication.
    Il ne choisit pas le verdict : le code le déduit de `comparaison`.
    Tous les champs sont obligatoires pour que l'ordre soit respecté."""
    articles_applicables: list[str] = Field(
        max_length=3, description="Références des extraits qui fixent une règle pour CETTE clause ; vide si aucun"
    )
    citation_regle: str = Field(
        max_length=500, description="Phrase de l'extrait applicable recopiée mot pour mot ; vide si aucune règle"
    )
    valeur_clause: str = Field(
        max_length=300, description="Ce que la clause prévoit sur ce point, ou « non précisé »"
    )
    comparaison: Comparison
    risk_level: RiskLevel
    explanation: str = Field(max_length=500, description="Une ou deux phrases claires, cohérentes avec la comparaison")
    suggested_correction: Optional[str] = Field(max_length=300, description="Seulement si contredit, sinon null")
