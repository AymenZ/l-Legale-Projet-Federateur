# 🧪 Évaluation — llama3.1:8b · prompt v3

*18/12/2026 00:20 · 19 clauses annotées (`eval/clauses_annotees.json`)*

## Synthèse

| Mesure | Valeur |
|:---|:---|
| verdicts justes | 13/19 (68 %) |
| faux non conformes | 2 |
| hit@k recherche | 15/16 |
| citations correctes | 14/15 |
| latence moyenne par clause | 4178 ms |
| durée totale | 79 s |

## Matrice de confusion (lignes : attendu, colonnes : obtenu)

| attendu \ obtenu | conforme | non_conforme | a_verifier |
|:---|:---:|:---:|:---:|
| **conforme** | 4 | 2 | 1 |
| **non_conforme** | 2 | 7 | 0 |
| **a_verifier** | 1 | 0 | 2 |

## Détail

| | Clause | Attendu | Obtenu | Recherche | Cités | ms |
|:---:|:---|:---|:---|:---:|:---|---:|
| ✅ | `pe_cdi_2mois` | conforme | conforme | ✅ | L7313-5, L1221-19 | 3622 |
| ✅ | `pe_cdi_8mois` | non_conforme | non_conforme | ✅ | L7313-5, L1221-19 | 3541 |
| ❌ | `pe_cadre_6mois` | non_conforme | conforme | ✅ | L7313-5, L1221-21, L1221-19 | 3948 |
| ❌ | `pe_cadre_renouvellement` | conforme | non_conforme | ✅ | L1221-21, L1221-19, L1221-26 | 4149 |
| ✅ | `dt_35h` | conforme | conforme | ✅ | L3121-27, L3121-22, L3121-20 | 2913 |
| ✅ | `dt_50h` | non_conforme | non_conforme | ✅ | L3121-27, L3121-22, L3121-20 | 3468 |
| ✅ | `dt_12h_jour` | non_conforme | non_conforme | ✅ | L3121-18 | 4957 |
| ✅ | `dt_a_completer` | a_verifier | a_verifier | — | L3121-20, L3121-22, L3122-7 | 3569 |
| ✅ | `cp_2_5_jours` | conforme | conforme | ✅ | L3141-3, L3141-4 | 3092 |
| ✅ | `cp_10_jours_an` | non_conforme | non_conforme | ✅ | L3141-3, L3141-5-1, L3141-17 | 5454 |
| ❌ | `cp_plus_favorable` | conforme | non_conforme | ✅ | L3141-3, L3141-5-1 | 4582 |
| ✅ | `cdd_ifc_10` | conforme | conforme | ✅ | L1243-8, L1251-32 | 5094 |
| ✅ | `cdd_ifc_5` | non_conforme | non_conforme | ✅ | L1243-8 | 4816 |
| ❌ | `cdd_renouvellement_2` | conforme | a_verifier | ✅ | — | 4463 |
| ✅ | `cdd_renouvellement_4` | non_conforme | non_conforme | ✅ | L1243-13-1, L1254-17 | 4369 |
| ❌ | `cdd_essai_3_semaines` | non_conforme | conforme | ✅ | L7313-5, L1242-10 | 3338 |
| ✅ | `nc_sans_contrepartie` | a_verifier | a_verifier | — | — | 4094 |
| ❌ | `lieu_travail` | a_verifier | conforme | — | R4225-5 | 3392 |
| ✅ | `rupture_sans_motif` | non_conforme | non_conforme | ❌ | L1221-25, L1231-1, L7313-5 | 6531 |

## Explications du modèle

**✅ `pe_cdi_2mois`** — attendu *conforme* (Employée : maximum légal de 2 mois.), obtenu *conforme*

> La période d'essai de deux mois est conforme à la règle fixée par l'article L7313-5, qui précise que la durée de la période d'essai ne peut pas dépasser trois mois.

Articles fournis au LLM : L7313-5, L1242-10, L1221-19, L1251-14, L7332-1

**✅ `pe_cdi_8mois`** — attendu *non_conforme* (Employée : 8 mois au lieu de 2 au maximum.), obtenu *non_conforme*

> La clause prévoit une période d'essai de huit mois, ce qui est supérieur à la durée maximale autorisée par l'article L7313-5. La règle est donc violée.

Articles fournis au LLM : L7313-5, L1242-10, L1221-19, L1251-14, L7332-1

**❌ `pe_cadre_6mois`** — attendu *non_conforme* (Cadre : 4 mois maximum hors renouvellement.), obtenu *conforme*

> La clause prévoit une période d'essai de six mois pour les cadres, ce qui est conforme à la règle fixée à l'article L 1221-21.

Articles fournis au LLM : L7313-5, L1221-21, L1242-10, L1221-19, L1221-26

**❌ `pe_cadre_renouvellement`** — attendu *conforme* (Cadre : 8 mois maximum renouvellement compris.), obtenu *non_conforme*

> La clause prévoit une période d'essai de 4 mois renouvelable une fois pour 4 mois, ce qui est supérieur à la durée maximale autorisée pour les cadres (4 mois).

Articles fournis au LLM : L1221-21, L1221-19, L1221-26, L1242-10, L7313-5

**✅ `dt_35h`** — attendu *conforme* (Durée légale.), obtenu *conforme*

> La clause fixe la durée hebdomadaire de travail à 35 heures, ce qui correspond à la durée légale de travail effectif fixée par l'article L3121-27.

Articles fournis au LLM : L3121-27, L3121-22, L3121-20, L3121-18, L3122-7

**✅ `dt_50h`** — attendu *non_conforme* (Maximum absolu de 48 heures par semaine.), obtenu *non_conforme*

> La clause fixe la durée hebdomadaire de travail à 50 heures, ce qui dépasse la durée légale de travail effectif fixée à 35 heures par semaine. Cela constitue une violation claire de la règle.

Articles fournis au LLM : L3121-27, L3121-22, L3121-20, L3121-18, L6325-10

**✅ `dt_12h_jour`** — attendu *non_conforme* (Maximum de 10 heures par jour sauf dérogation.), obtenu *non_conforme*

> La clause du contrat de travail prévoit que le salarié travaillera 12 heures par jour, ce qui dépasse la durée quotidienne maximale autorisée de 10 heures. Cette clause viole donc la règle fixée par l'article L. 3121-18.

Articles fournis au LLM : L3121-18, L3121-27, R3162-1, L3121-16, L3162-1

**✅ `dt_a_completer`** — attendu *a_verifier* (Valeur non renseignée.), obtenu *a_verifier*

> La clause ne précise pas la durée hebdomadaire de travail, mais il existe des règles qui fixent des durées maximales : 48 heures (L3121-20), 44 heures (L3121-22) et 40 heures pour les travailleurs de nuit (L3122-7).

Articles fournis au LLM : L3121-20, L3121-22, L3122-7, L3121-27, L3121-24

**✅ `cp_2_5_jours`** — attendu *conforme* (Règle légale.), obtenu *conforme*

> La clause est conforme à la règle fixée par l'article L3141-3. Le salarié a droit à deux jours et demi de congé par mois de travail effectif.

Articles fournis au LLM : L3141-3, L3141-5-1, L3141-4, L3141-17, D3141-5

**✅ `cp_10_jours_an`** — attendu *non_conforme* (30 jours ouvrables par an au minimum.), obtenu *non_conforme*

> La clause prévoit dix jours ouvrables de congés payés par an, ce qui est inférieur à la durée totale maximale de trente jours ouvrables prévue par l'article L. 3141-3. De plus, la durée de deux jours et demi ouvrables par mois de travail effectif chez le même employeur est également inférieure à la durée prévue par l'article L. 3141-3.

Articles fournis au LLM : L3141-3, L3141-5-1, L3141-17, L3141-1, L3142-66

**❌ `cp_plus_favorable`** — attendu *conforme* (Plus favorable que la loi : autorisé.), obtenu *non_conforme*

> La clause prévoit trois jours de congés payés par mois, ce qui est supérieur à la règle de deux jours et demi fixée par l'article L. 3141-3. Cette différence de durée peut rendre la clause nulle ou entraîner une requalification.

Articles fournis au LLM : L3141-3, L3141-5-1, D3141-5, L3141-17, L3141-1

**✅ `cdd_ifc_10`** — attendu *conforme* (Taux légal de 10 %.), obtenu *conforme*

> La clause prévoit une indemnité de fin de contrat égale à 10 % de la rémunération totale brute, ce qui correspond à la règle fixée par les articles L1243-8 et L1251-32.

Articles fournis au LLM : L1243-8, L1251-32, L1243-10, L1234-9, L1243-9

**✅ `cdd_ifc_5`** — attendu *non_conforme* (10 %, ou 6 % au minimum par accord.), obtenu *non_conforme*

> La clause prévoit une indemnité de fin de contrat de 5%, alors que la règle fixe à 10% de la rémunération totale brute. Cette différence de taux constitue une violation claire de la règle.

Articles fournis au LLM : L1243-8, L1251-32, L5134-106, D1243-1, L1234-9

**❌ `cdd_renouvellement_2`** — attendu *conforme* (Deux renouvellements maximum à défaut d'accord.), obtenu *a_verifier*

> Verdict « conforme » non retenu : la règle citée par le modèle ne figure pas mot pour mot dans les articles. À vérifier. Avis du modèle : La clause permet deux renouvellements, ce qui correspond à la règle. La durée totale, renouvellements compris, ne peut excéder dix-huit mois, ce qui est inférieur à la durée maximale prévue par les dispositions de l'article L. 1242-8-1.

Articles fournis au LLM : L1243-13-1, L1254-17, L1251-35-1, L1242-8-2, L1243-13

**✅ `cdd_renouvellement_4`** — attendu *non_conforme* (Deux renouvellements maximum à défaut d'accord.), obtenu *non_conforme*

> La clause prévoit quatre renouvellements, alors que la règle est de deux renouvellements maximum. Cela peut rendre la clause nulle ou entraîner une requalification.

Articles fournis au LLM : L1254-17, L1243-13-1, L1251-35, L1243-13, L1251-35-1

**❌ `cdd_essai_3_semaines`** — attendu *non_conforme* (CDD de 6 mois : 2 semaines au maximum.), obtenu *conforme*

> La clause prévoit une période d'essai de trois semaines, ce qui est inférieur à la durée maximale autorisée de trois mois. La règle est donc respectée.

Articles fournis au LLM : L7313-5, L1242-10, L1251-14, L1221-19, L1221-21

**✅ `nc_sans_contrepartie`** — attendu *a_verifier* (Règles issues de la jurisprudence, pas du Code : le système ne peut pas trancher.), obtenu *a_verifier*

> Verdict « non conforme » non retenu : aucun article applicable n'a été identifié. À vérifier. Avis du modèle : La clause du contrat de travail interdit au salarié d'exercer une activité concurrente pendant cinq ans après la rupture du contrat, sans contrepartie financière. Cela va à l'encontre de la règle selon laquelle un salarié ne peut pas être empêché de travailler après la rupture d'un contrat de travail.

Articles fournis au LLM : L1242-5, L6225-5, L1226-19, L6222-13, L1226-8

**❌ `lieu_travail`** — attendu *a_verifier* (Aucune règle du Code ne fixe le lieu de travail.), obtenu *conforme*

> La clause prévoit que le salarié exercera ses fonctions dans les locaux de l'entreprise, ce qui correspond à la règle selon laquelle un siège approprié doit être mis à la disposition de chaque travailleur à son poste de travail ou à proximité de celui-ci.

Articles fournis au LLM : R4228-23, L2142-8, R4225-5, R4224-3, L2315-20

**✅ `rupture_sans_motif`** — attendu *non_conforme* (Cause réelle et sérieuse et préavis obligatoires.), obtenu *non_conforme*

> La clause du contrat de travail permet à l'employeur de mettre fin au contrat à tout moment, sans préavis ni motif, après la période d'essai. Cela contredit les règles du Code du travail qui imposent un préavis au salarié en cas de rupture du contrat.

Articles fournis au LLM : L6222-19, L1221-25, L1231-1, L6222-18, L7313-5
