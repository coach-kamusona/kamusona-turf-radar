# Kamusona Turf Radar — historiques automatiques
© 2026 Coach Kamusona — Tous droits réservés.

## Mettre à jour
Si l'édition Performance précédente est déjà installée, remplacer uniquement app.py dans le dépôt existant. Ne pas supprimer les autres fichiers. L'archive complète est destinée à la sauvegarde et contient aussi tous les moteurs et les tests.

## Fonctionnement
Ouvrir une course réelle à venir. L'appli effectue automatiquement une tentative de lecture des historiques détaillés et affiche la progression. Les résultats enrichissent Performance et Hidden Horse. Vert : historiques dans la discipline disponibles pour tous les partants actifs, orange : une partie, rouge : aucun historique détaillé exploitable. Cela ne signifie pas que tous les critères sont renseignés. Le compteur est limité aux partants actifs et à la discipline de la course.

Les données sont réutilisées dans la session sans requête répétée à chaque interaction. En cas d'échec, la simulation sportive de base reste utilisable ; cliquer sur « Recharger les performances détaillées PMU » pour réessayer. L'actualisation générale réinitialise également les captures. Aucun chargement automatique pour les courses déjà parties, le mode démonstration ou les courses manuelles. Les archives avant départ ne sont pas modifiées. Les captures expirées, d'une autre date/course, d'une autre heure ou de partants différents sont refusées.

## Contrôle
62 tests pytest réussis, deux avertissements de dépendances non bloquants. Vérification avec PMU simulé : succès, réutilisation, échec, récupération partielle, relance, course terminée et mauvaise identité de course. Les vérifications antérieures de sauvegarde et bilan restent valides. Aucun essai en direct sur Streamlit Cloud ni sur le PMU réel dans cette exécution. Le premier chargement peut prendre plusieurs secondes selon le réseau ; l'interface publique du PMU peut évoluer. Aucune promesse de couverture ou de réussite prédictive. Les pondérations et méthodes n'ont pas changé.
