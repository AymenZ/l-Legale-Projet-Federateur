# Données d'exemple

Échantillons réels pour prototyper la brique IA (Séance 3). Les quatre contrats servent d'entrées de test
et les deux fichiers `.parquet` forment le corpus du RAG. Ce sont des données publiques.

## contrats/

| Fichier | Source | Remarque |
|---|---|---|
| `cdi_modele_code_travail_numerique.pdf` | Code du travail numérique (code.travail.gouv.fr), modèle de CDI, mis à jour le 17/11/2025 | Modèle officiel, texte extractible |
| `cdd_modele_officiel.pdf` | Code du travail numérique (code.travail.gouv.fr), modèle de CDD | Modèle officiel, même source que le CDI |
| `cdd_modele_legalplace.pdf` | Legalplace, modèle de CDD généraliste | Modèle privé, usage test uniquement ; vérifier les conditions avant de republier |
| `cdi_modele_legalplace.pdf` | Legalplace, modèle de CDI généraliste (13 articles, dont non-concurrence et confidentialité) | Modèle privé, usage test uniquement ; vérifier les conditions avant de republier |

## corpus/

| Fichier | Contenu | Source |
|---|---|---|
| `code_travail.parquet` | Code du travail : 9 774 lignes (articles), version du 2025-01-09. Colonnes utiles : `num` (ex. `L1221-19`), `texte`, `etat`, `dateFin`, `fullSectionsTitre` | Hugging Face `louisbrulenaudet/code-travail`, fichier `data/train-00000-of-00001.parquet` (Apache-2.0) |
| `fiches_travail_emploi.parquet` | Fiches pratiques du ministère du Travail : 5 708 morceaux de texte issus de 260 fiches, avec embeddings BGE-M3 (1024 dimensions) déjà calculés | data.gouv.fr, « Fiches pratiques Travail Emploi vectorisées » (Licence Ouverte 2.0) |
