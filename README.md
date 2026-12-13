# rtlconso.fr : nouveau site

Site d'actualité automatique sur la consommation, sur le modèle d'optiquali.fr :

- **le robot** (`pipeline/`) publie environ 6 articles par jour et des brèves « Le fil conso » toutes les 30 minutes de 6 h à 21 h,
  dans 8 rubriques : Rappels de produits, Prix & pouvoir d'achat, Arnaques & litiges, Droits des consommateurs, Énergie,
  Banque & assurance, Télécoms, Alimentation (+ International en secours) ;
- **les rappels de produits** viennent en priorité des données ouvertes RappelConso (`pipeline/rappelconso.py`) ;
- **les anciennes pages WordPress** sont reprises mot pour mot, à la même adresse (barre finale comprise), dans `content/guides/` ;
- photos : Wikimedia Commons uniquement (ni logo, ni graphique, ni schéma).

Tout se règle dans `config.yaml`.

## Secrets GitHub (Settings → Secrets and variables → Actions)

`FTP_SERVER`, `FTP_USERNAME`, `FTP_PASSWORD`, `FTP_DOSSIER` (dossier du site sur le FTP, suivi de `/`), `GROQ_API_KEY`, `GEMINI_API_KEY`, `BREVO_API_KEY`.

## Fichier du Bureau

`outils/installer_tache.ps1` (à lancer une fois sur le PC) crée la tâche qui écrit `rtlconso_en_cours.txt` sur le Bureau.

**Ne jamais supprimer la base de données OVH** : elle est partagée avec d'autres sites.

## Réveil extérieur (cron-job.org)

GitHub lance mal les horaires programmés : cron-job.org appelle l'API GitHub (workflow_dispatch, corps `{"ref":"main"}`)
sur `.github/workflows/publication.yml`, à 18 et 48 de chaque heure de 6 h à 20 h (heure de Paris).
Sans paramètre, c'est un passage complet (articles + brèves). Le robot rattrape son retard : jusqu'à 4 articles
et 4 brèves par passage (`max_par_passage`). L'horaire GitHub reste en secours ; la file « concurrency » évite les doublons.
