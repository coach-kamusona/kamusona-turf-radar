# KAMUSONA TURF RADAR — par Coach Kamusona
Refonte indépendante à partir de Kamusona Turf V48 fourni le 22 décembre 2026.
Nom affiché sans numéro de version. Révision technique 49.

## Installation
1. Télécharger le ZIP complet et le décompresser.
2. Pour ne pas toucher à Kamusona Turf, utiliser le dépôt existant **kamusona-turf-radar**.
3. Déposer tous les fichiers .py à la racine, plus requirements.txt et les README. Remplacer les fichiers du même nom. Le dossier tests est facultatif pour le déploiement, mais fourni.
4. Commit changes, puis redémarrer Streamlit avec Manage app → Reboot app.
   Branche réellement utilisée (souvent main), chemin app.py, Python 3.12.
   Ne pas déposer le ZIP lui-même. Ne pas supprimer l'application Turf existante.
5. Pour lancer localement : python -m pip install -r requirements.txt puis python -m streamlit run app.py.
   Pour les tests : python -m pip install pytest puis python -m pytest -q.

## Changements
- Interface V48 et styles Logique, Mix, Surprises, Hasard, Frère et Gaby préservés.
- COMPO_CACHES : Quinté = jusqu'à 3 cachés ; Quarté = 2 ; Tiercé = 1. Pas de troisième forcé.
- Nouveau radar_hidden.py : utilise p_top5 - p_top2 du moteur sportif sans poids marché. Les performances détaillées, lorsqu'elles sont chargées, alimentent le moteur radar indépendant (distance, hippodrome, conditions, entourage, classe, écarts numériques disponibles). Les données manquantes ne sont pas inventées.
- La presse et les cotes servent à identifier la sous-estimation, pas à calculer la note sportive. Presse exploitable à partir de 3 sources renseignées après contrôle des numéros. Comparaison des rangs de cotes seulement avec un marché complet ; cote élevée isolée signalée comme telle.
- Sur la page de course, ouvrir « Radar Hidden Horse — historiques et critères », puis cliquer « Charger les performances détaillées PMU ». Si le flux échoue, l'ancien calcul technique reste utilisable. Si les partants ne correspondent plus, actualiser les données et le panorama d'historique.
- Moteur heuristique fixe et jusqu'à trois profils ; tableau des critères et des motifs. Le radar détaillé et les cartes Surprises utilisent la même sélection. L'ancien radar presse dans Consensus est conservé comme méthode distincte.
- Avant accès aux tickets sur course PMU, vérification de l'heure prévue et statut programme. Pas de nouvelle archive après cette heure. Archive des candidats Radar (y compris vide = abstention) et groupe témoin de même taille ; archives rechargées ne remplacent pas une course déjà présente.
- Arrivées : cumul prospectif exige une archive horodatée avant départ et l'arrivée définitive PMU sans ex æquo ; données manuelles et recalculs non inclus. Colonnes places 3–5 et gagnant. Ancien historique non marqué conservé à l'export, exclu de ce cumul. Comparer les groupes de même taille, pas les gains fictifs.
- Le mode Démo est explicitement fictif et ne peut pas produire d'archive PMU. Les courses hors PMU ont l'analyse technique mais pas d'archive prospective faute d'heure officielle.

## Limites
- Le flux PMU est public non documenté, sans garantie de disponibilité. La récupération en direct n'a pas été retestée pour cette livraison ; tests sur fixtures et UI locale.
- L'historique détaillé se charge sur demande. Cotes et programme ont un cache et peuvent évoluer avant le départ ; aucune garantie contre un départ avancé/non-partant entre actualisations. L'heure de programme n'est pas une preuve de l'heure réelle.
- Les scores/estimations ne sont pas calibrés ni validés sur un historique prospectif de centaines de courses. Aucune garantie de gain. Le tiers de chevaux oublié n'est pas forcé. Le résultat du 22/12 n'a pas servi à régler les données du moteur.
- Les archives et journaux sont en session Streamlit, export CSV nécessaire. Horodatage importé validé syntaxiquement mais non authentifié. Les tests historiques V48 restent des diagnostics rétrospectifs pouvant souffrir de fuite d'information ; ne pas les confondre avec le cumul prospectif.
- Les ex æquo sont exclus du cumul prospectif ; les rapports et paiements ne sont pas simulés. Le volet Arrivées conserve l'affichage des diagnostics existants.
- Aucune mise automatique, aucune connexion à un compte opérateur. Version non déployée sur le compte de l'utilisateur, pas de test physique Android/iPhone.

© 2026 Coach Kamusona — Tous droits réservés.
