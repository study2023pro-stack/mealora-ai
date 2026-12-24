# Mealora AI · Préparation des données

Intelligence Artificielle Avancée · Phase 04 · 23 décembre 2026

## Objectif et provenance

Le corpus d'intentions prépare un futur classifieur BiLSTM. Le catalogue de recettes sera interrogé par un moteur de recherche structuré pour filtrer les plats et composer des menus. Le futur assistant utilisera le contexte de la conversation pour conserver les contraintes et orienter la demande vers le traitement adapté.

Les textes et recettes ont été créés pour Mealora AI avec assistance de l'IA. Le corpus anglais ne contient aucun dialogue utilisateur réel. Les messages du jeu de défi ont été rédigés séparément, avec la même forme d'assistance. Les fichiers originaux sont inclus dans la version locale. Toute publication doit être autorisée par le responsable du projet. CLINC150 a été écarté pour sa taxonomie généraliste. Les conditions d'accès à RecipeNLG et les droits sur les recettes sous-jacentes ne permettaient pas d'établir l'autorisation nécessaire à un déploiement public. USDA Foundation Foods reste une option pour un calcul nutritionnel documenté. L'IPC marocain présente des indices agrégés et ne fournit pas les prix unitaires nécessaires. [Audit des sources et licences](../architecture/DATA_PROVENANCE.md).

## Corpus conversationnel

Les douze classes couvrent l'ouverture et la clôture de la conversation, l'aide, la recommandation générale ou par ingrédients disponibles, le budget, le régime, les exclusions, le menu hebdomadaire, la nutrition, la liste de courses et la modification d'un menu existant. La demande principale détermine la classe. Par exemple, un menu hebdomadaire végétarien à 200 MAD reste un menu hebdomadaire. Le régime et le budget restent présents dans le texte. [Définitions et règles d'annotation](../architecture/NLP_PIPELINE.md).

Le texte d'origine est conservé. La version normalisée applique Unicode NFKC, retire les artefacts HTML courants et certains caractères de contrôle, uniformise la casse et réduit les espaces. Les négations, devises, chiffres, unités et noms d'ingrédients sont conservés. Les contrôles distinguent les doublons exacts, les doublons après normalisation et les quasi-doublons détectés par similarité de Sørensen–Dice sur des trigrammes de caractères. Le seuil fixé à 0,84 ne couvre pas toutes les paraphrases sémantiques.

Les familles de formulations sont fixées avant la séparation. Le programme regroupe les exemples liés puis répartit les groupes par classe avec la graine 42. Les objectifs 70/15/15 ont été atteints au niveau global. La séparation empêche qu'une famille connue apparaisse à la fois dans plusieurs partitions. Le test est figé par une empreinte SHA-256 et la validation est réservée à la sélection du futur modèle.

| Ensemble | Effectif | Observations |
| --- | ---: | --- |
| Corpus brut et validé | 360 | 30 exemples par classe, 120 familles, 0 rejet |
| Entraînement | 252 | 21 exemples par classe, 84 familles |
| Validation | 54 | 3 ou 6 exemples par classe, 18 familles |
| Test | 54 | 3 ou 6 exemples par classe, 18 familles |
| Défi distinct | 30 | 16 à classer, 6 à clarifier, 4 demandes non prises en charge et 4 hors domaine |

L'audit lexical a détecté zéro paire au seuil retenu. Zéro chevauchement a été observé entre les partitions et le défi pour les identifiants, familles, textes normalisés et quasi-doublons détectés. Les messages du corpus ont une médiane de 9 unités séparées par des espaces et une longueur maximale de 18. Le jeu de défi ajoute des contraintes combinées, des formulations inhabituelles de budget, des ingrédients inédits et des demandes qui nécessitent une clarification.

## Catalogue de recettes

Les 30 recettes d'origine ont été validées, sans doublon ni rejet. Elles sont réparties entre dix petits-déjeuners, dix déjeuners et dix dîners. Les recettes regroupent 154 entrées d'ingrédients, dont 65 ingrédients normalisés distincts. Toutes les entrées ont une quantité et une unité. Les mesures, portions et durées sont indicatives. Les cinq descriptions « Moroccan-inspired » reflètent des choix d'ingrédients et d'assaisonnements. Les essais en cuisine et la validation culturelle restent à effectuer.

Les règles sur les ingrédients fournissent des métadonnées pour l'ensemble du catalogue. Elles attribuent notamment 25 étiquettes végétariennes et 17 étiquettes véganes. L'analyse des ingrédients déclarés laisse ouvertes les questions de contamination croisée, de préparation et de formulation des produits. Les valeurs nutritionnelles et estimations de coût sont inconnues pour les 30 recettes. Les 65 lignes de référence MAD décrivent les ingrédients en attendant des relevés vérifiables. [Schéma et limites des métadonnées](../architecture/DATA_SCHEMA.md).

## Reproductibilité et limites

Exécuter `python -m scripts.data.pipeline` depuis la racine puis `python -m scripts.data.pipeline --check`. La deuxième commande vérifie les octets des 14 artefacts générés et l'empreinte du test. Les quatre cellules de code du [notebook](../../notebooks/01_dataset_engineering.ipynb) ont été exécutées sous Windows avec CPython 3.12.16. L'exécution sur Google Colab reste à vérifier. Les [statistiques de qualité](../../evaluation/metrics/dataset_quality.json), les [statistiques de séparation](../../evaluation/metrics/split_statistics.json) et les [figures](../../evaluation/figures/) sont calculées par le pipeline.

Le corpus de 30 exemples par classe est un corpus pilote. Il reste en dessous de la cible de 100 à 200 exemples par classe et reflète un style de rédaction synthétique. Le catalogue de 30 recettes est conçu pour la démonstration et reste en dessous de la cible indicative de 500 à 2 000 recettes. Les mesures de qualité décrivent les données. L'adaptation du vocabulaire Keras sur l'entraînement, l'encodage des séquences et des classes, l'entraînement du BiLSTM et l'évaluation restent des travaux de phase 05.
