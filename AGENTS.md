# AGENTS.md

Instructions pour les agents IA (Claude Code, Codex, Cursor…) qui travaillent sur ce repo.

## Git : règle absolue

- **Ne jamais faire de `git commit`.**
- **Ne jamais faire de `git push`.**
- Les commits et les push sont faits uniquement par les membres du groupe, sous leur propre nom :
  l'historique Git sert à noter la contribution de chacun.
- L'agent peut modifier des fichiers et lire l'état du repo (`git status`, `git diff`, `git log`),
  mais il laisse toujours les changements non commités.

## Architecture

- Lire `docs/adding-an-algorithm.md` avant d'ajouter un algo, et `docs/git-workflow.md` pour les branches.
- Chaque étape (détection, lecture, résolution) a une interface dans `src/sudoku_cv/core/interfaces.py`
  et un registre dans `core/registry.py`. Un nouvel algo = un nouveau fichier enregistré, rien d'autre.
- Un détecteur renvoie toujours 4 coins ordonnés, quelle que soit sa méthode.
- Ne pas modifier `core/` sans le signaler : tout le groupe en dépend.
- La config (paramètres, chemins de poids) reste dans `configs/`, jamais en dur dans le code.
