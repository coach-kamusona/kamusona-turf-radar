# KAMUSONA TURF RADAR
By Coach Kamusona — moteur Hidden Horse 2.0, édition autonome.

## Déploiement mobile
Déposer uniquement app.py, requirements.txt et README.md à la racine du dépôt GitHub.
Le code Python et les moteurs sont intégrés dans app.py. Pas besoin de créer de sous-dossiers.
Déployer sur Streamlit Community Cloud avec la branche réellement affichée dans GitHub, le chemin app.py et Python 3.12.
Lancer localement : python -m pip install -r requirements.txt puis python -m streamlit run app.py.

## Fonctionnalités et limites
Les moteurs, le radar, les simulations, les pronostics statistiques par jeu, le bilan, les archives et le backtesting de la V2 modulaire sont conservés.
Les exemples sont générés en mémoire. Les rapports et jeux de données JSON fournis dans le ZIP modulaire ne sont pas inclus dans cette édition.
Les résultats sont des estimations non calibrées, sur données fictives en mode démo. Aucun pari automatique ni garantie de gain. Le flux réel, notamment PMU, n'est pas fourni.
Import JSON / CSV possible. Les archives SQLite sont créées dans data/ au démarrage ; le stockage sur Streamlit Cloud peut être éphémère. Exporter régulièrement les résultats.
Le thème de base suit les préférences Streamlit avec les accents Kamusona. Pour imposer le thème sombre de la version modulaire, créer ensuite .streamlit/config.toml sur GitHub si souhaité.
Les sources modulaires sont disponibles dans l'archive Kamusona_Hidden_Horse_V2_PRO.zip.
