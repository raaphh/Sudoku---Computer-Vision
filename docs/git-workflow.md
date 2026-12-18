# Workflow Git

L'historique de commits sert à noter la contribution de chacun :
**chacun commite et pousse son propre travail, sous son nom.**

## Branches

```
main        stable, démontrable, protégée ; un tag par jalon
└── develop intégration ; toutes les PR arrivent ici
    ├── feature/core              types, interfaces, registres, config   (à fusionner EN PREMIER)
    ├── feature/data              collecte, annotation, conversion, split
    ├── feature/rectification     warp + découpe en 81 cases
    ├── feature/detect-opencv     détecteur 1 : contours OpenCV
    ├── feature/detect-unet       détecteur 2 : segmentation U-Net
    ├── feature/detect-yolo       détecteur 3 : YOLOv8 + affinage des coins
    ├── feature/recog-cnn         CNN de lecture des chiffres
    ├── feature/solver            validateur, solveur, réparation des erreurs de lecture
    ├── feature/rendering         superposition de la solution
    ├── feature/evaluation        métriques, benchmark, MLflow
    ├── feature/explainability    Grad-CAM / SHAP, cas d'échec
    ├── feature/api               FastAPI
    ├── feature/frontend          Next.js
    └── feature/docker            Dockerfiles, docker-compose
```

Pour une expérience ponctuelle : `exp/<sujet>` (ex. `exp/unet-resnet-encoder`),
avec le lien du run MLflow dans la PR. Pour un correctif : `fix/<sujet>`.

## Règles

- On part toujours de `develop` à jour : `git switch develop && git pull`.
- Une PR vers `develop` = 1 relecture par un autre membre.
- Messages de commit : `feat(detect-yolo): ...`, `fix(solver): ...`, `docs: ...`, `exp(unet): ...`.
- On ne modifie `core/` qu'en accord avec le groupe : tout le monde en dépend.
- Tags sur `main` : `v0.1-cadrage`, `v1.0-intermediaire` (23 janv.), `v2.0-finale`.
