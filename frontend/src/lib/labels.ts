import type { Comparison, RiskLevel, Verdict } from "@/api/types";

export const VERDICT_LABEL: Record<Verdict, string> = {
  conforme: "Conforme",
  non_conforme: "Non conforme",
  a_verifier: "À vérifier",
};

export const RISK_LABEL: Record<RiskLevel, string> = { faible: "Faible", moyen: "Moyen", eleve: "Élevé" };

export const COMPARISON_LABEL: Record<Comparison, string> = {
  respecte: "La clause respecte la règle",
  contredit: "La clause contredit la règle",
  non_precise: "La clause ne précise pas l'information",
  aucune_regle: "Aucun article ne fixe de règle",
};

export const CATEGORY_LABEL: Record<string, string> = {
  objet_fonctions: "Objet et fonctions",
  lieu_travail: "Lieu de travail",
  duree_contrat: "Durée du contrat",
  periode_essai: "Période d'essai",
  duree_travail: "Durée du travail",
  remuneration: "Rémunération",
  conges_payes: "Congés payés",
  protection_sociale: "Protection sociale",
  convention_collective: "Convention collective",
  rupture: "Rupture",
  non_concurrence: "Non-concurrence",
  mobilite: "Mobilité",
  confidentialite: "Confidentialité",
  autre: "Autre",
};

export const ROLE_LABEL = { client: "Client", juriste: "Juriste", admin: "Administrateur" } as const;
export const LAWYER_STATUS_LABEL = {
  pending: "En attente", approved: "Validé", rejected: "Refusé", suspended: "Suspendu",
} as const;
export const ANALYSIS_STATUS_LABEL = { pending: "En cours", success: "Terminée", failed: "Échec" } as const;
