# 🧪 Évaluation — llama3.1:8b · prompt v2

*18/12/2026 00:09 · 19 clauses annotées (`eval/clauses_annotees.json`)*

## Synthèse

| Mesure | Valeur |
|:---|:---|
| verdicts justes | 13/19 (68 %) |
| faux non conformes | 6 |
| hit@k recherche | 15/16 |
| citations correctes | 10/16 |
| latence moyenne par clause | 3494 ms |
| durée totale | 66 s |

## Matrice de confusion (lignes : attendu, colonnes : obtenu)

| attendu \ obtenu | conforme | non_conforme | a_verifier |
|:---|:---:|:---:|:---:|
| **conforme** | 2 | 5 | 0 |
| **non_conforme** | 0 | 9 | 0 |
| **a_verifier** | 0 | 1 | 2 |

## Détail

| | Clause | Attendu | Obtenu | Recherche | Cités | ms |
|:---:|:---|:---|:---|:---:|:---|---:|
| ❌ | `pe_cdi_2mois` | conforme | non_conforme | ✅ | L1221-19 | 4773 |
| ✅ | `pe_cdi_8mois` | non_conforme | non_conforme | ✅ | L1221-21, L7332-1 | 3674 |
| ✅ | `pe_cadre_6mois` | non_conforme | non_conforme | ✅ | L1221-19 | 3273 |
| ❌ | `pe_cadre_renouvellement` | conforme | non_conforme | ✅ | L1221-21 | 4562 |
| ✅ | `dt_35h` | conforme | conforme | ✅ | L3121-27 | 2943 |
| ✅ | `dt_50h` | non_conforme | non_conforme | ✅ | L3121-27 | 2995 |
| ✅ | `dt_12h_jour` | non_conforme | non_conforme | ✅ | L3121-18 | 2860 |
| ✅ | `dt_a_completer` | a_verifier | a_verifier | — | — | 2838 |
| ❌ | `cp_2_5_jours` | conforme | non_conforme | ✅ | L3141-3, L3141-5-1 | 3681 |
| ✅ | `cp_10_jours_an` | non_conforme | non_conforme | ✅ | L3142-66 | 3059 |
| ❌ | `cp_plus_favorable` | conforme | non_conforme | ✅ | L3141-3 | 3344 |
| ✅ | `cdd_ifc_10` | conforme | conforme | ✅ | L1243-8 | 4857 |
| ✅ | `cdd_ifc_5` | non_conforme | non_conforme | ✅ | L1243-8 | 3742 |
| ❌ | `cdd_renouvellement_2` | conforme | non_conforme | ✅ | L1254-17 | 4262 |
| ✅ | `cdd_renouvellement_4` | non_conforme | non_conforme | ✅ | L1254-17, L1243-13-1 | 3470 |
| ✅ | `cdd_essai_3_semaines` | non_conforme | non_conforme | ✅ | L1221-19 | 3235 |
| ❌ | `nc_sans_contrepartie` | a_verifier | non_conforme | — | L1242-5 | 3332 |
| ✅ | `lieu_travail` | a_verifier | a_verifier | — | — | 2708 |
| ✅ | `rupture_sans_motif` | non_conforme | non_conforme | ❌ | L1221-25 | 2785 |

## Explications du modèle

**❌ `pe_cdi_2mois`** — attendu *conforme* (Employée : maximum légal de 2 mois.), obtenu *non_conforme*

> La clause prévoit une période d'essai de deux mois, ce qui est conforme à l'article L1221-19 du Code du travail qui précise que la durée maximale de la période d'essai pour les employés est de deux mois. Cependant, la clause ne précise pas si le contrat est à durée déterminée ou indéterminée, ce qui pourrait poser problème si le contrat était à durée déterminée.

Articles fournis au LLM : L1242-10, L1221-19, L1221-21, L1251-14, L7332-1

**✅ `pe_cdi_8mois`** — attendu *non_conforme* (Employée : 8 mois au lieu de 2 au maximum.), obtenu *non_conforme*

> La clause fixe une période d'essai de huit mois, ce qui est supérieur à la durée maximale autorisée pour les cadres (huit mois, mais cela est précisé dans un article spécifique à la création ou reprise d'entreprise, L7332-1).

Articles fournis au LLM : L1242-10, L1221-19, L1221-21, L7313-5, L7332-1

**✅ `pe_cadre_6mois`** — attendu *non_conforme* (Cadre : 4 mois maximum hors renouvellement.), obtenu *non_conforme*

> La clause fixe la durée de la période d'essai à 6 mois pour les cadres, ce qui est supérieur à la durée maximale autorisée par l'article L1221-19 (4 mois pour les cadres).

Articles fournis au LLM : L1221-21, L1242-10, L1221-19, L1221-26, L1221-20

**❌ `pe_cadre_renouvellement`** — attendu *conforme* (Cadre : 8 mois maximum renouvellement compris.), obtenu *non_conforme*

> La clause prévoit une période d'essai de quatre mois renouvelable une fois pour une durée de quatre mois. Cela contredit l'article L1221-21 qui précise que la période d'essai peut être renouvelée une fois si un accord de branche étendu le prévoit, mais que la durée de la période d'essai, renouvellement compris, ne peut pas dépasser huit mois pour les cadres.

Articles fournis au LLM : L1221-21, L1221-19, L1242-10, L1221-26, L1221-25

**✅ `dt_35h`** — attendu *conforme* (Durée légale.), obtenu *conforme*

> La clause fixe la durée hebdomadaire de travail à 35 heures, ce qui correspond à la durée légale de travail effectif fixée par l'article L3121-27. La clause ne contredit aucun article du Code du travail.

Articles fournis au LLM : L3121-27, R5213-79-1, L3121-20, L3121-22, L3122-7

**✅ `dt_50h`** — attendu *non_conforme* (Maximum absolu de 48 heures par semaine.), obtenu *non_conforme*

> La durée hebdomadaire de travail fixée à 50 heures est supérieure à la durée légale de travail effectif des salariés à temps complet, qui est de 35 heures par semaine (L3121-27).

Articles fournis au LLM : R5213-79-1, L3121-27, L3121-20, L3121-22, L3121-18

**✅ `dt_12h_jour`** — attendu *non_conforme* (Maximum de 10 heures par jour sauf dérogation.), obtenu *non_conforme*

> La clause impose 12 heures de travail par jour, ce qui est supérieur à la durée quotidienne maximale autorisée par l'article L3121-18 (10 heures).

Articles fournis au LLM : L3121-18, L3121-27, L3132-15, L3123-2, R3132-11

**✅ `dt_a_completer`** — attendu *a_verifier* (Valeur non renseignée.), obtenu *a_verifier*

> La clause ne précise pas si elle s'applique à un salarié à temps complet ou à temps partiel, ni si elle concerne un travailleur de nuit ou non. Il est donc impossible de déterminer si la clause est conforme ou non à la réglementation en vigueur.

Articles fournis au LLM : L3121-20, R5213-79-1, L3121-22, L3122-7, L3121-27

**❌ `cp_2_5_jours`** — attendu *conforme* (Règle légale.), obtenu *non_conforme*

> La clause prévoit deux jours et demi de congés payés par mois de travail effectif, ce qui est supérieur à la durée maximale de 2 jours ouvrables par mois prévue par l'article L. 3141-5-1 pour certaines périodes.

Articles fournis au LLM : L3141-3, L3141-5-1, L3141-17, L3142-66, L3142-41

**✅ `cp_10_jours_an`** — attendu *non_conforme* (30 jours ouvrables par an au minimum.), obtenu *non_conforme*

> La clause prévoit 10 jours de congés payés par an, ce qui est supérieur à la durée maximale de 9 jours ouvrables prévue par l'article L. 3142-66.

Articles fournis au LLM : L3141-3, L3141-17, L3142-66, L3142-41, L3142-120

**❌ `cp_plus_favorable`** — attendu *conforme* (Plus favorable que la loi : autorisé.), obtenu *non_conforme*

> La clause attribue 3 jours ouvrables de congés par mois de travail effectif, ce qui est supérieur à la durée maximale de 2 jours et demi ouvrables par mois fixée à l'article L. 3141-3.

Articles fournis au LLM : L3141-3, L3141-5-1, L3141-17, L3142-41, L3142-66

**✅ `cdd_ifc_10`** — attendu *conforme* (Taux légal de 10 %.), obtenu *conforme*

> La clause est conforme aux dispositions du Code du travail. En effet, elle prévoit une indemnité de fin de contrat égale à 10 % de la rémunération totale brute versée, ce qui correspond à l'article L1243-8. Cette indemnité est versée à l'issue du contrat, en même temps que le dernier salaire, ce qui correspond également à l'article L1243-8. La clause ne contredit aucun article du Code du travail.

Articles fournis au LLM : L1243-8, L1251-32, L1243-10, D1243-1, L1234-9

**✅ `cdd_ifc_5`** — attendu *non_conforme* (10 %, ou 6 % au minimum par accord.), obtenu *non_conforme*

> La clause indique que l'indemnité de fin de contrat est égale à 5 % de la rémunération totale brute, ce qui est inférieur à la règle fixée par l'article L. 1243-8 qui prévoit 10 %.

Articles fournis au LLM : L1243-8, L1251-32, L5134-106, D1243-1, L1234-9

**❌ `cdd_renouvellement_2`** — attendu *conforme* (Deux renouvellements maximum à défaut d'accord.), obtenu *non_conforme*

> La clause permet deux renouvellements, ce qui est conforme à l'article L. 1254-17. Cependant, la durée totale des renouvellements ne peut excéder dix-huit mois, ce qui est inférieur à la durée maximale prévue à l'article L. 1254-12. La clause est donc non conforme.

Articles fournis au LLM : L1243-13-1, L1254-17, D4622-47, R5213-79, D1242-7

**✅ `cdd_renouvellement_4`** — attendu *non_conforme* (Deux renouvellements maximum à défaut d'accord.), obtenu *non_conforme*

> La clause permet 4 renouvellements, alors que le Code du travail ne permet que 2 renouvellements maximum pour un contrat de travail à durée déterminée.

Articles fournis au LLM : L1254-17, L1243-13-1, R5213-79, L1251-35, L1243-13

**✅ `cdd_essai_3_semaines`** — attendu *non_conforme* (CDD de 6 mois : 2 semaines au maximum.), obtenu *non_conforme*

> La clause prévoit une période d'essai de trois semaines, ce qui est inférieur à la durée maximale autorisée pour les agents de maîtrise et les techniciens (trois mois).

Articles fournis au LLM : L1242-10, L1221-19, L1221-21, L1251-14, L7313-5

**❌ `nc_sans_contrepartie`** — attendu *a_verifier* (Règles issues de la jurisprudence, pas du Code : le système ne peut pas trancher.), obtenu *non_conforme*

> La clause interdit au salarié d'exercer une activité concurrente pendant 5 ans sans contrepartie financière. Cela contredit l'article L. 1242-5 qui interdit de conclure un contrat de travail à durée déterminée pour un accroissement temporaire de l'activité pendant 6 mois après un licenciement pour motif économique. La clause impose une durée de non-concurrence supérieure à la durée de l'interdiction de contrat de travail à durée déterminée.

Articles fournis au LLM : L1242-5, R5213-79-2, D1222-1, L6225-5, L1251-9

**✅ `lieu_travail`** — attendu *a_verifier* (Aucune règle du Code ne fixe le lieu de travail.), obtenu *a_verifier*

> Verdict « non conforme » proposé sans article du Code pour l'appuyer : à vérifier. Avis du modèle : La clause indique que le salarié exercera ses fonctions dans les locaux de l'entreprise situés 10 rue de la Paix, 75002 Paris. Cependant, aucun extrait du Code du travail ne précise que le lieu de travail doit être spécifié de cette manière. Par conséquent, il est impossible de déterminer si la clause est conforme ou non à la réglementation.

Articles fournis au LLM : R4228-23, L2142-8, R4225-5, R4224-3, R4228-22

**✅ `rupture_sans_motif`** — attendu *non_conforme* (Cause réelle et sérieuse et préavis obligatoires.), obtenu *non_conforme*

> La clause permet à l'employeur de mettre fin au contrat à tout moment, sans préavis ni motif, après la période d'essai. Cela contredit l'article L. 1221-25 qui précise que le salarié doit être prévenu dans un délai qui ne peut être inférieur à 24 heures en deçà de huit jours de présence.

Articles fournis au LLM : R5213-79-2, L1221-25, L1231-1, L6222-18, L6222-19
