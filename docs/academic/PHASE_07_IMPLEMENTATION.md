# Mealora AI · Phase 07 · Interface Streamlit V6

**Bilan PASS** pour l'interface locale **v0.5.0**, les vérifications Chrome et le point de reprise. Coût supplémentaire **0 MAD**.

## Application

| Page | Fonctionnalités |
| --- | --- |
| AI Assistant | Accueil personnalisé, trois raccourcis, historique et demandes contextuelles, suggestions BiLSTM v0.3.1 et contrôle de périmètre indépendant. Les réponses structurées présentent les recettes, le menu et les quantités. |
| Explore Recipes | Recherche dans les 30 recettes, fiches par type de repas et vue pleine largeur avec ingrédients, préparation, coût et nutrition disponible. La recherche est conservée au retour. |
| Meal Planner | Budget hebdomadaire en MAD, navigation sur sept jours, remplacement d'un créneau sur confirmation, lien vers les courses et export CSV. Le bouton Plan with AI prépare une demande dans le champ de conversation. |
| Shopping List | Quantités du menu, saisie manuelle, unités compatibles, ajout, suppression, trois filtres et progression. La synchronisation conserve les ajouts manuels et les coches dont les quantités sont inchangées. |
| Settings | Nom d'utilisateur facultatif, anglais et MAD, mode clair, mode sombre désactivé et réinitialisation confirmée. |

La spécification V6 écrite guide l'interface. Le monogramme SVG reprend les tracés approuvés et la palette vert forêt, sauge, crème et blanc. Les recettes utilisent un pictogramme local par type de repas. Streamlit fournit son propre mécanisme de repli de la barre latérale et son champ de conversation natif. Les cartes et la liste s'empilent sur les petites fenêtres. Le nom, les préférences, le menu et les courses sont propres à la session.

Le modèle v0.3.1 reste expérimental. L'inférence autonome charge v0.3.0 par défaut. Les deux jeux d'intentions anglais sont synthétiques. Le catalogue est petit, les prix sont incomplets et aucune donnée nutritionnelle sourcée n'est fournie. Les estimations utilisent les données de prix disponibles, avec un état explicite pour le coût incomplet. Les quantités des courses correspondent aux ingrédients nécessaires au menu. Un nom présent dans le garde-manger sert au classement des recettes et à l'affichage du client CLI. Le filtrage des ingrédients dépend des données déclarées et ne garantit pas la sécurité allergénique.

## Lancement et vérification

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m compileall -q app.py src scripts tests
.\.venv\Scripts\python.exe -m scripts.data.pipeline --check
.\.venv\Scripts\python.exe -m scripts.data.intent_v031 --check
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests
.\.venv\Scripts\python.exe -m scripts.chatbot --demo
```

L'application s'ouvre sur [localhost](http://127.0.0.1:8501). Les tests AppTest d'initialisation ont été adaptés au nouvel écran. La dernière exécution complète a réussi 80 tests avec 21 avertissements Keras sur le masquage. L'exécution autorisée a résolu les cinq erreurs de dossiers temporaires rencontrées dans le bac à sable Windows et a supprimé les dossiers de test sous `exports/`. Les vérifications des dépendances, de la compilation et des deux jeux figés ont réussi. Les douze démonstrations de la Phase 06 ont produit des données identiques octet pour octet à la preuve existante.

## Vérification visuelle

Chrome piloté par Playwright a vérifié les cinq pages en 1366 × 768, 1920 × 1080 et 390 × 844. Le parcours a exercé le focus et l'activation au clavier, les échanges contextuels, le retour de la fiche recette, le remplacement confirmé et annulé, l'export CSV, le budget, la synchronisation des courses, l'enregistrement du nom et le repli de la barre latérale. Sur la fenêtre étroite, le test attend l'ouverture de la barre latérale avant de naviguer et confirme que les courses s'affichent sur une colonne. Le délai observé précédemment ne s'est pas reproduit. Les six captures ont été actualisées. Un test isolé a reçu HTTP 200 sur `/` et `/_stcore/health`, puis a fermé le processus et le port.

[Assistant](../screenshots/phase07-assistant.png) · [Recettes](../screenshots/phase07-recipes.png) · [Fiche recette](../screenshots/phase07-recipe-details.png) · [Menu](../screenshots/phase07-planner.png) · [Courses](../screenshots/phase07-shopping.png) · [Paramètres](../screenshots/phase07-settings.png)

## Point de reprise

- Le tag annoté `v0.5.0` désigne le commit `67392b0a06fe434bfd80ba9ac1aab25f787372fc`. Le contrôle des 37 fichiers préparés pour le commit a vérifié la liste des chemins, les espaces et les signatures courantes de secrets.
- Archive ZIP et reçu SHA-256. Empreinte `eed5a89a9dda89c73cbb97369e0b83915fa44892f7d90cddaedd96a855e73986`. Les CRC, la référence du commit, les exclusions et les octets des 179 fichiers correspondent au tag.
- La première restauration sous le dossier du projet a atteint la limite de longueur de chemin Windows dans quatre tests. La restauration dans un dossier temporaire plus court a réussi les 80 tests, les deux vérifications de données et les douze démonstrations. Les résultats des démonstrations correspondent octet pour octet à la référence. Les deux endpoints Streamlit ont renvoyé HTTP 200. Le serveur et le dossier temporaire ont été supprimés.
- Les archives v0.1.0 à v0.4.0 correspondent à leurs reçus. Les jeux figés, modèles et résultats d'évaluation correspondent à la référence `dbded62`. La Phase 08 reste soumise à une autorisation distincte.
