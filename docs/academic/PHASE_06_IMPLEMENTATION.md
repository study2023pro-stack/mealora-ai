# Mealora AI · Phase 06 · Chatbot et recommandation

**Bilan PASS** pour le backend local et le point de reprise. Durée observée de la vérification initiale à la restauration et sa revue, environ 27 minutes.

## Périmètre et fonctionnement

Le backend local V0.4.0 relie la classification d'intentions, les 30 recettes du catalogue, le calcul des prix en MAD et la planification. Le client CLI reçoit un message et conserve l'objet de session retourné par `Chatbot.turn`. L'état est propre à chaque session. Il contient les portions, le type de repas, le régime, les aliments à exclure, les allergies déclarées, le garde-manger, les préférences, le budget et le menu courant. Un changement de menu proposé reste en attente jusqu'à confirmation. Une annulation conserve le menu initial et une réinitialisation efface l'état.

| Module | Fonction |
| --- | --- |
| `src/conversation/routing.py` | Délimitation du périmètre et contrôle des suggestions d'intention |
| `src/conversation/entities.py` | Extraction des contraintes et des prix depuis les formulations anglaises prises en charge |
| `src/conversation/state.py`, `service.py`, `responses.py` | État, dialogue, clarification et réponses structurées |
| `src/recommendation/repository.py`, `engine.py` | Catalogue, portions, filtrage et classement |
| `src/recommendation/budget.py` | Réconciliation des unités et calcul détaillé des estimations |
| `src/planning/weekly.py` | Vingt-et-un créneaux, remplacements et consolidation des ingrédients |
| `scripts/chatbot.py` | Démonstration interactive et scénarios indépendants |

Le BiLSTM V0.3.1 est chargé avec le mécanisme existant de vérification de l'artefact. Il propose l'intention et fournit son score. Le contrôle de périmètre est indépendant de ce score. Les demandes explicites peuvent suivre des règles déterministes, y compris si le chargement du modèle échoue. Une demande incertaine déclenche une clarification. V0.3.0 reste le modèle par défaut de l'API d'inférence autonome. La Phase 05B a mesuré une exactitude de 75/95 sur le nouveau test et un F1 macro de validation de 0,740474. Deux objectifs de progression avaient été manqués. Trois demandes de défi hors périmètre ou non prises en charge avaient reçu des prédictions confiantes. [Modèle et limites](PHASE_05B_REPORT.md).

## Recommandation, coût et planification

Les filtres stricts précèdent le classement. Le type de repas, les étiquettes dérivées des ingrédients, les exclusions, les signaux d'allergènes, le temps maximal et le garde-manger exclusif éliminent les incompatibilités. Parmi les recettes éligibles, le score favorise la couverture du garde-manger, la réduction des ingrédients manquants et les préférences renseignées. Le résultat conserve les quantités et instructions du catalogue, la source, les portions recalculées et une explication de sélection. Les limites de l'écran d'allergènes sont affichées. Une allergie que le catalogue ne permet pas d'interpréter bloque les recommandations jusqu'à clarification ou réinitialisation.

Le calcul multiplie la quantité mise à l'échelle par le prix de référence divisé par sa quantité de référence. Il rapproche g et kg, puis ml et l. Les autres mesures gardent leur unité. Chaque ligne est arrondie au centime supérieur. Un prix nul explicitement fourni est distinct d'un prix inconnu. Sans toutes les lignes, le résultat est partiel ou inconnu et sa conformité au budget reste à vérifier. Le budget par repas s'applique à l'ensemble des portions. Le budget de la semaine porte sur les 21 créneaux. Les prix de démonstration sont des données d'essai.

Le menu est établi du lundi au dimanche, avec petit-déjeuner, déjeuner et dîner. Le choix déterministe favorise la variété et réserve le coût des options les moins chères pour les créneaux restants lorsque le budget est vérifiable. Les créneaux non remplis portent leur motif. La consolidation additionne les quantités par ingrédient et unité. La liste de courses omet les noms présents dans le garde-manger et invite l'utilisateur à vérifier son stock réel.

## Démonstrations exécutées

Les exemples ont été rédigés pour la Phase 06. Les traces contiennent les entrées exactes, les réponses, les quantités, les lignes de coût et les 21 créneaux des menus. [Traces exécutées](../../evaluation/phase06_demonstrations.json).

| Scénario | Entrée ou séquence | Résultat observé | Statut |
| --- | --- | --- | --- |
| Dîner végétarien | `Suggest a vegetarian dinner for 4 people.` | Trois choix pour quatre, dont Spiced eggplant and tomato stew | PASS |
| Ingrédients disponibles | `Suggest dinner using red lentils and carrots.` | Red lentil and carrot pot utilise les deux ingrédients | PASS |
| Exclusion | `Find me lunch without tomatoes.` | Trois recettes sans tomate déclarée, dont Lemon lentil and cucumber bowl | PASS |
| Prix complets | Dîner végétalien sous 25 MAD et six prix d'essai | Red lentil and carrot pot, **7,35 MAD** | PASS |
| Prix manquants | `Suggest a dinner under 25 MAD.` | Les options demeurent non vérifiées. La réponse indique les prix à compléter | PASS |
| Semaine | `Build a seven-day vegetarian meal plan for 2 people.` | **21/21** créneaux, estimation complète indisponible sans prix | PASS |
| Contraintes impossibles | `Build a seven-day vegan meal plan using only carrots.` | **0/21** créneaux et motif de l'incompatibilité | PASS |
| Correction | Dîner végétarien sans ail, puis `Actually make it vegan. Allow garlic again.` | Régime végétalien appliqué, exclusion d'ail retirée | PASS |
| Remplacement | Menu, `Replace dinner in my plan.`, `Friday`, `confirm` | Créneau demandé, remplacement présenté, puis appliqué après confirmation | PASS |
| Hors périmètre | `Book a hotel with dinner included.` | Action refusée par le contrôle de périmètre | PASS |
| BiLSTM réel | `I'm craving a recipe for dinner.` puis correction végétalienne | Intention `recommend_recipe`, score **0,957477**, route modèle, puis prise en compte de la correction | PASS |
| Isolation | Dîner végétarien, réinitialisation, nouvelle session | Aucune préférence héritée après réinitialisation ou entre sessions | PASS |

Avec un prix d'essai de 1 MAD par unité de référence disponible (kg, l ou unité originale), le contrôle hebdomadaire indépendant a rempli 21 créneaux à **93,92 MAD** sous une limite de 100 MAD. À 1 MAD, il a rempli un seul créneau à 0,99 MAD et laissé la semaine non vérifiée.

## Vérification et reproduction

```powershell
.\.venv\Scripts\python.exe -m scripts.chatbot --demo
.\.venv\Scripts\python.exe -m scripts.data.pipeline --check
.\.venv\Scripts\python.exe -m scripts.data.intent_v031 --check
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
```

Les 50 tests précédents et les 22 tests ajoutés ont réussi (72 réussites, 15 avertissements Keras de propagation du masque, 12,76 secondes). Les douze démonstrations, les deux pipelines de données, la compilation et `pip check` ont réussi. Les endpoints Streamlit `/` et `/_stcore/health` ont renvoyé HTTP 200. Le serveur isolé et son port 60410 ont été fermés.

Les modèles et les ensembles d'évaluation sont inchangés. Empreintes SHA-256 des modèles V0.3.0 `ccaa42166af82e76529e0f2ee8f2844d4bf2481dcbf88b423a024d986506ae25` et V0.3.1 `58c256adf675bb3ef51f46434006a9dd8076be68d35102ae1fd384eb631cdb00`. Le test figé d'origine conserve `d1b26edc6b4984a0be0b60c2bd779f80fe28dceb77b944c7b49975cbe0686edf`, et le test de la Phase 05B conserve `2390539de0f4ac09d3aabc0f34d75afec6169408d7e7935deb49c2e18cc828f8`. Coût supplémentaire **0 MAD**.

## Limites et suite

Le routage et l'extraction ciblent des formulations anglaises. Le nombre de recettes et les variantes de plats restent limités. Les habitudes couvertes concernent le temps, la cuisine et les ingrédients préférés. Le garde-manger est suivi par noms et ne garantit pas la quantité en stock. Les modifications portent sur un créneau à la fois. Les valeurs nutritionnelles et les prix de marché restent inconnus. La Phase 07 pourra intégrer l'API dans Streamlit après autorisation.

## Point de reprise V0.4.0

- Commit d'implémentation `a4591b6ee8863c9051da47f8ea9d0b9572857792`. Tag annoté `v0.4.0`, objet `5dad08d72f73c24dfe2c1781b8ba383966b3bf83`. Les 19 fichiers prévus ont été revus et les contrôles d'index ont vérifié les espaces et l'absence des signatures courantes de secrets ou d'e-mails.
- Archive V0.4.0, 2 794 322 octets, SHA-256 `85e1c9ba9048b279f2b87f33a0a921c7ffb3b3064812e36da5b94ad1c25f9fed`. Les CRC, l'identifiant Git, les exclusions et les octets des 158 fichiers correspondent au tag. Reçu SHA-256.
- La restauration dans un dossier temporaire isolé a vérifié les pipelines Phase 04 et 05B, les 72 tests et les douze scénarios. Les sorties restaurées correspondent octet pour octet à la preuve du tag. Le dossier de restauration et les fichiers temporaires de comparaison des démonstrations ont été supprimés.
- Les archives V0.1.0, V0.2.0 et V0.3.0 ont conservé leurs empreintes. Le commit documentaire de clôture sur main ajoute la preuve après création du tag.
