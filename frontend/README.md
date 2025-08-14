
# INTERCOS - Maquettes React (Mockups)

Ce projet fournit des maquettes interactives (front-only) correspondant aux spécifications fonctionnelles INTERCOS.
- Vite + React + TypeScript
- TailwindCSS (classes utilitaires déjà incluses via `src/index.css`)
- Routing, pages et faux backend mémoire

## Démarrage
```bash
npm install
npm run dev
```

## Pages principales
- `/login` : Connexion et choix du profil (filiale, siège, direction)
- `/dashboard` : Tableaux de bord (indicateurs clés, synthèses, alertes)
- `/import` : Import CSV/XLSX, validations et grille éditable
- `/reconciliation` : Réconciliation (vues globale/comptable/détaillée) avec visibilité croisée
- `/audit` : Piste d'audit (démo)

## Remarques
- Données stockées en mémoire; rafraîchir la page réinitialise l'état (sauf seed).
- Les validations et algorithmes d'appariement sont simplifiés pour démonstration.
