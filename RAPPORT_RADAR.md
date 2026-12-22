# Rapport de vérification — KAMUSONA TURF RADAR
22 décembre 2026 — Coach Kamusona
- Base V48 fournie : 28 tests d'origine et 6 nouveaux, **34 réussis**.
- Compilation Python 3.12 réussie. Streamlit 1.69.0, numpy 2.3.5, pandas 2.2.3.
- Deux avertissements de dépréciation non bloquants hérités de l'environnement/consensus.
- AppTest avec fixtures : accueil vide, mode démo, ouverture Quinté, récupération simulée de l'historique détaillé, cartes Radar et archive, zéro exception. Une fixture qualifie deux candidats, l'archive conserve les deux et le groupe témoin. Une autre fixture unitaire vérifie les trois candidats, la composition 2+3 et l'abstention.
- Vérification spécifique : présence de [5,13,14] dans les cinq lorsque les trois sont transmis au composeur (ordre de tête [16,7,2]). Ce cas de régression ne démontre PAS une amélioration prédictive.
- Contrôles : non-partants exclus, pas de remplissage artificiel, presse invalide rejetée, historique hors délai ou identités incompatibles rejetés, indicateur 3–5, archivage après départ refusé.
- Pas de test réseau PMU réel cette fois, pas de test physique sur téléphone, pas de déploiement. L'application utilise les connecteurs existants.
- Limites détaillées dans README_RADAR.md, notamment évaluation prospective non encore validée, données manquantes, archives session et ex æquo.
