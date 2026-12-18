# Front (Next.js)

Application web du projet : elle n'embarque aucun modèle et ne parle qu'à l'API Python.

| Page | Rôle | Route API |
|---|---|---|
| `/` Résoudre | importer une photo, choisir le détecteur, voir les grilles détectées, lues et résolues, exporter | `POST /solve` |
| `/compare` Comparer | les détecteurs côte à côte sur la même image, avec leur latence | `POST /compare` |
| `/grid` Grille | saisir ou corriger une grille à la main et la résoudre | `POST /solve/grid` |

## Lancer en développement

```bash
npm install
npm run dev          # http://localhost:3000 (l'API doit tourner sur http://localhost:8000)
```

Autre adresse d'API : `NEXT_PUBLIC_API_URL=http://... npm run dev`.
⚠️ Cette variable est figée au **build** : en production (Docker), elle se passe en argument de build.

## Structure

```
src/
  app/                 pages (layout, /, /compare, /grid)
  components/
    views/             le contenu de chaque page (composants client)
    SudokuBoard.tsx    grille 9x9 : chiffres lus, solution, conflits, cases incertaines, saisie
    ImageWithGrids.tsx image + contour des grilles détectées (coins renvoyés par l'API)
    ImagePicker.tsx    glisser-déposer, fichier, appareil photo
    Feedback.tsx       latences et messages d'erreur
  lib/
    api.ts             client typé de l'API (types calqués sur api/app/schemas.py)
    sudoku.ts          libellés, export, conversions de grille
```

## Vérifier

```bash
npm run lint && npm run build
```
