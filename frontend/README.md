# Frontend I-Légale — Next.js + Tailwind

Interface web d'I-Légale : accueil, connexion / inscription, **console d'analyse**, historique, rapport détaillé,
annuaire et espace juriste, administration. Elle ne parle qu'au backend (`http://localhost:8000`).

## Lancer

Prérequis : Node.js 20.9 ou plus, et le backend démarré (voir le README à la racine : base, service IA, API).

```powershell
cd frontend
npm install
Copy-Item .env.local.example .env.local
npm run dev
```

Ouvrir **http://localhost:3000**. Comptes de test du seed : `sarah.client@example.com` / `maitre.dupont@example.com`,
mot de passe `Password123!`.

| Commande | Effet |
|---|---|
| `npm run dev` | Serveur de développement (port 3000, rechargement automatique) |
| `npm run build` | Build de production (vérifie aussi les types) |
| `npm run start` | Sert le build de production |
| `npm run typecheck` | Vérification TypeScript seule |

> Utiliser **`localhost`** partout (et non `127.0.0.1`) : le cookie de session est `SameSite=Strict`, il n'est
> envoyé que si le frontend et l'API sont sur le même site.

## Arborescence

```text
frontend/
├── src/
│   ├── app/                         # une page = un dossier (App Router)
│   │   ├── layout.tsx               # polices, barre de navigation, pied de page, session
│   │   ├── page.tsx                 # accueil
│   │   ├── connexion/  inscription/ # authentification
│   │   ├── analyse/                 # console d'analyse (page principale)
│   │   ├── historique/              # liste filtrable des analyses
│   │   ├── analyses/[id]/           # rapport détaillé, partage, annotations
│   │   ├── juristes/                # annuaire (clients)
│   │   ├── espace-juriste/          # analyses partagées, profil (juristes)
│   │   ├── admin/                   # statistiques, juristes, utilisateurs, audit
│   │   └── compte/                  # profil, mot de passe, suppression du compte
│   ├── api/                         # SEULE couche qui appelle le réseau
│   │   ├── client.ts                # fetch, URL (NEXT_PUBLIC_API_URL), token, erreurs, délais
│   │   ├── types.ts                 # types alignés sur les DTOs du backend
│   │   └── auth.ts analyses.ts lawyers.ts admin.ts
│   ├── context/AuthContext.tsx      # session de l'utilisateur
│   ├── components/
│   │   ├── analysis/                # InputForm, AnalysisProgress, ResultCard, ClauseCard, ClauseList
│   │   ├── layout/                  # Navbar, Footer, PageHeader, RequireAuth
│   │   ├── auth/AuthShell.tsx
│   │   └── ui/                      # Button, Field, Alert, Badges, Spinner, Misc (Card, Tabs, Pagination…)
│   └── lib/                         # libellés français, formatage des dates et latences
├── public/images/                   # photos de l'accueil (voir plus bas)
└── .env.local.example
```

Règle : **les composants n'appellent jamais `fetch`** et ne contiennent aucune URL. Tout passe par `src/api/`.

## La console d'analyse (`/analyse`)

- **Saisie** : texte collé, ou fichier PDF / DOCX glissé-déposé (10 Mo max, vérifié avant l'envoi). Un bouton remplit
  un exemple de clause.
- **4 états explicites** (`idle`, `loading`, `success`, `error`) dans `app/analyse/page.tsx`.
- **Texte court (≤ 4 000 caractères)** : `POST /api/v1/analyze` en mode synchrone → **201 Created** et résultat immédiat.
- **Contrat complet ou fichier** : dépôt (`POST /contracts`), puis analyse en tâche de fond (**202**), suivie par
  `GET /analyses/{id}` toutes les 3 s jusqu'au résultat.
- **Pendant le chargement** : bouton désactivé (pas de double envoi), étapes animées, chronomètre, squelette du rapport.
- **Résultat** (`ResultCard`) : risque global, nombre de clauses par verdict, **indice de confiance coloré**, latence,
  modèle et version du prompt. Puis une carte par clause : verdict, règle citée mot pour mot, valeur de la clause,
  comparaison, correction suggérée, articles cités (extrait au clic). Filtre par verdict.
- **Erreurs** : 422 affichée sous le champ concerné (messages traduits) ; bannière rouge si l'API est injoignable ou
  trop lente ; message de l'IA si l'analyse échoue.

### L'indice de confiance

La consigne demande un badge vert (≥ 85 %), orange (60–84 %) ou rouge (< 60 %). Le modèle ne fournit pas de probabilité
fiable : le badge affiche donc la **« Fiabilité des sources »**, c'est-à-dire la part des clauses dont le verdict s'appuie
sur au moins un article vérifié du Code du travail (`source_backed_rate`, calculé par le backend). Le libellé et
l'infobulle le disent explicitement.

## Session et sécurité

- Le **token d'accès** (15 min) est gardé **en mémoire** uniquement, jamais dans `localStorage`.
- Le **refresh token** est dans un **cookie httpOnly** posé par le backend (illisible par le JavaScript, donc à l'abri
  d'une injection de script). Au chargement de la page et sur un 401, le client le réutilise une fois.
- `RequireAuth` redirige vers la connexion et masque les pages d'un autre rôle ; le vrai contrôle d'accès reste fait
  par l'API.
- La redirection après connexion (`?next=`) n'accepte que des chemins internes.
- En-têtes de sécurité dans `next.config.ts` (`X-Frame-Options`, `nosniff`, `Referrer-Policy`, `Permissions-Policy`).

## Photos

L'accueil et les bandeaux utilisent trois photos de `public/images/` (licence Unsplash : usage gratuit). Sans elles,
un fond sombre les remplace.

| Fichier | Où | Taille |
|---|---|---|
| `hero-lawyer.jpg` | Fond de l'accueil (photo placée dans la moitié droite, fondu vers la gauche) | 2000 px, ~40 Ko |
| `hero-office.jpg` | Bandeaux des pages intérieures, écrans de connexion | 2000 px, ~200 Ko |
| `meeting.jpg` | Petite vignette de l'accueil | 900 px, ~55 Ko |

Pour changer une photo : garder le même nom de fichier, et la réduire avant de l'ajouter (les originaux de 5 000 px
pèsent plusieurs Mo). Par exemple avec `sharp`, déjà installé avec Next.js :

```powershell
node -e "require('sharp')('ma-photo.jpg').resize({width: 2000}).jpeg({quality: 80, mozjpeg: true}).toFile('public/images/hero-lawyer.jpg')"
```

## Démonstration de la Séance 5 (4 minutes)

1. **Interface** : accueil sur http://localhost:3000, puis connexion.
2. **Échantillon réel** : sur `/analyse`, « Remplir avec un exemple » (ou coller un extrait d'un contrat de `data/`),
   puis « Lancer l'analyse ».
3. **Asynchrone** : bouton désactivé, étapes et chronomètre, puis apparition du rapport (badge de fiabilité, latence).
4. **DevTools (F12 → Network, filtre Fetch/XHR)** : `POST analyze` → **201 Created**. Puis coller « trop court » et
   lancer : **422**, message sous le champ. Arrêter le backend et relancer : bannière « Serveur injoignable ».
