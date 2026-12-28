# Kamusona Turf Radar — mise à jour après audit Claude
© 2026 Coach Kamusona — Tous droits réservés.

Date : 22 décembre 2026. Base : édition historiques automatiques (62 tests).
Le nom de l'application, les couleurs de la marque, le dépôt et l'URL ne changent pas.

## Installation dans le dépôt existant
Décompresser l'archive CORRECTIF_5_FICHIERS. Dans le dépôt GitHub de Radar (et non
celui de Turf), branche déjà déployée, choisir Add file > Upload files, sélectionner
les 5 fichiers Python à la racine, puis Commit changes. Accepter le remplacement
des anciens fichiers. Ne pas importer le ZIP lui-même. Ne pas supprimer les autres
moteurs ni requirements.txt. Le dépôt doit déjà être celui de l'édition Performance/
historiques automatiques. Si le dépôt est plus ancien, utiliser plutôt l'archive complète
et préserver les fichiers supplémentaires existants. Streamlit : Manage app > Reboot
app si nécessaire. Python 3.12. Exécution locale : pip install -r requirements.txt,
puis python -m streamlit run app.py. Tests : python -m pip install pytest,
puis python -m pytest -q.

## Changements
- app.py : une seule zone Mon ticket (7 styles, dont Performance), variantes familiales
  et remplaçant, Gaby conservé. Pour Équilibré, Surprises et Pair/Impair, la zone principale
  affiche les variantes du nouveau moteur ; les anciens détails restent accessibles.
  Trois cartes Performance au maximum hors volets ; Simple/Couplé identiques regroupés
  en précisant les objectifs distincts. Radar principal résumé visible, radar presse
  secondaire replié. Fiches prometteuses et autres détails repliés. Tickets IA renommés.
- pmu_live.py : le lecteur réutilise le programme et les partants déjà normalisés.
  Il interroge seulement l'endpoint de performances détaillées. Budget d'attente 4,5 s
  pour cet enrichissement ; fallback technique, 4 tâches simultanées maximum côté
  serveur. Les demandes lentes peuvent continuer en arrière-plan sans modifier l'UI.
- app.py : historiques réutilisés dix minutes par course/peloton dans la session,
  invalidés si identité ou horaire change ; relance possible. Cotes lues sur les partants
  courants (cache partants 5 minutes, programme 10 minutes). Actualisation au prochain
  rerun : il n'y a pas de polling permanent d'une page inactive. L'heure de collecte et
  le nombre de chevaux dont l'historique est exploitable sont indiqués. Pas de garantie
  que tous les critères soient remplis même lorsque n/N est complet.
- app.py : capture avant départ effectuée automatiquement à l'ouverture, remplacée à la
  réouverture ou si les données suivies changent, jamais recalculée après départ.
  Conservation en session ; export/rechargement CSV identique. Les courses non ouvertes
  n'ont pas de capture. Les analyses rétrospectives restent possibles, mais ne sont pas
  des pronostics prospectifs et ne comptent pas dans le comparatif prospectif.
- performance.py : au lieu de choisir la combinaison maximale observée dans un tirage,
  calcul déterministe des probabilités marginales de rang du modèle exponentiel avec
  risque d'élimination indépendant (quadrature de Gauss-Laguerre, 64 points).
  Prend les meilleures marges de l'objectif sportif (ex. top 5 pour Quinté) ; pour
  un objectif ordonné, trie ensuite par probabilité de victoire. Les 10 000 tirages
  distincts servent uniquement aux fréquences conjointes affichées ; elles peuvent
  varier avec la graine. Ce choix n'est pas une optimisation garantie de la probabilité
  conjointe ni de l'espérance de gain.
- simulation.py : une cote absente n'annule plus les autres. Poids de marché minimal
  connu attribué aux absentes, puis renormalisation. Si plus de 50 % manquent, marché
  ignoré. Une hypothèse prudente, et non une estimation réelle de la cote absente.
- radar_hidden.py : pas de candidat caché avec cote inconnue ou inférieure à 6,
  ni dans les deux bases IA ou deux bases techniques. Jusqu'à trois profils qualifiés,
  sans remplissage artificiel. Critères sportifs et signes de sous-reconnaissance
  conservés. Le radar presse secondaire n'alimente pas ces tickets.
- tests/test_consultation.py, tests/test_hidden_v49.py, tests/test_performance.py :
  adaptation des tests d'interface et ajout de régressions.

## Vérification et limites
Consulter RESULTATS_TESTS.txt pour la sortie complète. Tests locaux Python 3.12 et
Streamlit AppTest avec PMU simulé. Pas de déploiement sur le compte, pas de test réseau
PMU en production, ni de validation sur téléphone réel. Le délai de 4,5 s concerne
seulement l'enrichissement historique, pas le chargement du programme et des partants.
Les changements de non-partants sont détectés dès que le flux actualisé les expose.
Une archive exportée doit être gardée si la session disparaît ; l'export reste sous
le volet Pronostics gardés avant le départ. Aucun nouvel accès privé ni pari automatique.
Les simulations restent des hypothèses non calibrées. 20–30 courses archivées avant
départ constituent un premier essai exploratoire, pas une preuve d'avantage ; comparer
les méthodes sur les mêmes courses et sur un échantillon beaucoup plus grand.

Résultat final : 68 tests réussis, 0 échec, 2 avertissements de dépendances
(anyio/pytest et pandas dans consensus.py), compilation Python réussie.
Les 10 graines ont donné exactement le même Quinté Performance sur le cas
synthétique de 17 partants. Vérifiés également : absence de cote partielle/
majoritaire, exclusion des favoris et bases, succès/échec/lenteur de collecte,
une seule requête d'historique, expiration à dix minutes, changement de peloton
et capture figée après départ.

- Correction après audit : les boutons Équilibré, Surprises et Pair / Impair gardent leurs tickets d'origine (prix, cercles jaunes, remplaçant) ; seul le bouton Performance utilise le nouveau moteur. — Coach Kamusona
- Pair / Impair : choix 🅰️ Strict / 🅱️ Mixte ; tickets cachés affichés aussi quand seul le Trio est proposé ; conseil petite course masqué à partir de 9 partants. — Coach Kamusona
- 7 boutons identiques dans Mon ticket : 3 cartes, « Autres jeux », « Pourquoi ces chevaux ». Doublons du bas supprimés. Course partie : tickets et radar figés d'après la capture 📌. Bilan comparant les 7 boutons. 71 tests. — Coach Kamusona
- Gaby automatique sans rien coller (liste devinée : favoris du matin + meilleurs sur le papier ; une liste collée passe devant ; bilan séparé). Collecte du soir réparée après minuit, avec rattrapage. 75 tests. — Coach Kamusona
- Liste de la presse gardée (changement de réglage, de page, de téléphone) ; curseur remplacé par des boutons ; « Ta liste collée est utilisée » sous Gaby ; bouton Effacer. 77 tests. — Coach Kamusona
- Gaby charge la liste d'Equidia depuis le PMU (secours : liste devinée) ; bouton 📥 Remplir avec la presse du PMU. 82 tests. — Coach Kamusona
- Page qui se met à jour seule au départ et à l'arrivée ; 📌 et résultats gardés sur le serveur ; sources et Couplés en double retirés. 85 tests. — Coach Kamusona
- 📋 Course hors PMU : on colle la page ZEturf entière (Ctrl + A), l'appli retrouve seule les chevaux, non-partants, cotes, hippodrome et heure. — Coach Kamusona
- Une ligne sous 👍 Logique : 🛡️ course sûre / 🟡 moyenne / ⚠️ floue, selon le nombre de chevaux réguliers. Aucune formule ni aucun ticket changé. — Coach Kamusona
- 💡 Conseil petite course accordé avec la ligne 🛡️ : ⭐ Super 4 conseillé seulement avec 3 chevaux réguliers, sinon affiché « risqué ». — Coach Kamusona
- 👴 Gaby : ligne « Oubliés par Equidia : … » (figée avec le 📌) ; le bouton 📥 Remplir n'écrit plus la ligne « Gaby: » en double. — Coach Kamusona
- 4 boutons devant (Logique, Performance, Surprises, Gaby), les 3 autres derrière « ➕ Autres styles » ; tous restent gardés dans les 📌 et le bilan. Texte de Gaby clarifié sans Equidia. — Coach Kamusona
- 🧭 Déduction : premier bouton, 6 méthodes votent (sans le Hasard) et donnent une seule réponse : solides, à discuter, un oublié, jouer ou passer. Gardée dans les 📌 et comptée à part dans le bilan. 99 tests. — Coach Kamusona
- 🧭 Déduction : version « avec l'oublié » pour Trio, Tiercé, Quarté, Super 4 et Multi, affichée à côté et comptée à part dans le bilan. — Coach Kamusona
- 👪 Pair / Impair devant ; presse : 3 réglages (IA, Mélange, Presse) et plus de bouton Calculer ; le compte à rebours de la liste avance tout seul. — Coach Kamusona
- 👨‍🍳 Recette du Coach : Trio 1 solide + 1 à discuter + l'oublié, Quarté 2+1+1, Quinté 2+2+1. Comptée à part dans le bilan. — Coach Kamusona
- 👨‍🍳 Recette du Coach pour 5 à 9 partants : 3 forts dans l'ordre + un 4e qui change (2 ZE4) ; comptée à part. Message clair quand il n'y a pas de recette. Rien ne change à partir de 10 partants. — Coach Kamusona
- 🟠 ZE4 (ZEturf) : on touche un cheval pour le faire avancer, on change le 4e, on remet au départ ; ordre exact de 5 à 9 partants, sans ordre à partir de 10. Le choix du Coach est gardé dans le 📌. — Coach Kamusona
- Audit du 28/12 : musiques à 2 chiffres, place vide dans l'historique, consensus avec non-partants sur page ZEturf, calibration sur 1 jour, JS inutile retiré. Bonus « rebond » après disqualification refusé. — Coach Kamusona
