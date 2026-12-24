# Développement du modèle de classification d’intentions

## Objectif et données

Mealora AI prépare un assistant de planification de repas. Le classifieur identifie l’objectif principal du message parmi 12 intentions. Le moteur de dialogue et le calcul des menus et des budgets relèvent d’une étape ultérieure. Le pilote anglais comporte 360 exemples synthétiques répartis entre 252 messages d’entraînement, 54 de validation et 54 de test figé. Le challenge contient 30 messages distincts.

## Prétraitement et architecture

Le prétraitement Phase 04 uniformise le texte tout en gardant les négations, montants, quantités et unités. La couche TextVectorization construit le vocabulaire à partir des messages d’entraînement, puis transforme chaque mot en indice. Dans `no butter under 120 mad.`, les cinq tokens restent distincts. Les 252 textes d’entraînement contiennent de 1 à 18 tokens, avec une moyenne de 8,68. La longueur retenue est de 24, avec remplissage à droite (indice 0) et un indice réservé aux mots inconnus (1). La table des intentions fournit les indices des classes. [Keras TextVectorization](https://keras.io/api/layers/preprocessing_layers/text/text_vectorization/).

L’embedding représente chaque token par un vecteur appris et masque le remplissage. Deux LSTM lisent la séquence dans des sens opposés pour exploiter l’ordre et le contexte de mots comme `no` et `without`. Une couche dense ReLU combine leurs représentations, puis le dropout régularise l’entraînement. La dernière couche Softmax renvoie douze scores dont la somme vaut un. [Keras Bidirectional](https://keras.io/api/layers/recurrent_layers/bidirectional/).

## Protocole expérimental

Adam optimise l’entropie croisée avec les batches d’entraînement. La validation surveille la perte et choisit l’essai selon le F1 macro. Elle fixe aussi le seuil d’abstention en mesurant la couverture et la proportion de prédictions acceptées qui sont correctes. Le modèle, le vocabulaire et le seuil doivent être figés avant de calculer les mesures sur le test et le challenge.

L’exactitude compte les prédictions correctes sur tous les exemples. La précision d’une classe mesure sa proportion de prédictions correctes et le rappel mesure sa proportion d’exemples retrouvés. Le F1 est leur moyenne harmonique. Le F1 macro donne le même poids à chaque classe. Sur la matrice de confusion, les lignes sont les classes attendues, les colonnes les classes prédites et la diagonale représente les réponses correctes. [Documentation des mesures scikit-learn](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.precision_recall_fscore_support.html).

## Résultats et limites

Trois essais BiLSTM ont été exécutés sur CPU. L’essai retenu utilise Adam avec un taux de 0,003. Son meilleur état a été restauré à l’époque 4, après 9 époques exécutées. Le vocabulaire appris contient 868 indices, y compris les deux indices réservés. Le modèle compte 82 860 paramètres entraînables. Il obtient 75,00 % d’exactitude à l’entraînement et 40,74 % en validation. Le F1 macro de validation est de 0,3494, en dessous de l’objectif de 0,75.

Le test figé donne 19 prédictions correctes sur 54 (35,19 %), une perte de 2,2867 et un F1 macro de 0,3272. La précision macro vaut 0,3304 et le rappel macro 0,3333. Quatre des six demandes de planning hebdomadaire sont classées comme demande de recette. Les salutations sont mieux reconnues, avec un F1 de 0,8333. [Matrice de confusion](../../evaluation/figures/confusion_matrix.png), [Mesures par intention](../../evaluation/metrics/test_metrics.json).

Au seuil de 0,60, la validation couvre 11 messages sur 54, dont 8 correctement classés. Sur le test, 2 des 8 réponses retenues sont correctes. Sur les 16 messages de classification du challenge, 4 sont correctement traités, 2 sont mal classés et 10 déclenchent une abstention. Deux demandes non prises en charge et une demande hors domaine obtiennent malgré tout une intention confiante. Cela limite l’usage du seuil seul pour le dialogue. [Challenge](../../evaluation/metrics/challenge_metrics.json).

Les neuf cellules de code ont été exécutées localement avec reprise du modèle figé après un problème d’affichage Windows. Le rechargement reproduit exactement les scores des exemples de contrôle dans cet environnement. L’exécution sur Google Colab reste à vérifier. [Notebook](../../notebooks/02_deep_learning_training.ipynb), [Vérification](PHASE_05_VERIFICATION.md).

Les exemples synthétiques et le faible effectif par classe limitent la portée des futures mesures. Le contrôle des ressemblances lexicales ne garantit pas l’indépendance sémantique. Les scores Softmax ne sont pas calibrés et une forte valeur peut accompagner une demande ambiguë ou hors domaine. Le catalogue contient 30 recettes avec des prix et valeurs nutritionnelles inconnus. La planification sous contrainte de budget reste une exigence des phases suivantes.
