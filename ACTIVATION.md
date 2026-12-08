# Activation du Radar Véhicules

## État actuel

Le workflow GitHub Actions est présent et actif. Il est planifié avec `*/5 * * * *` (fréquence minimale autorisée par GitHub Actions : 5 minutes). GitHub peut toutefois retarder les exécutions en période de charge.

Le programme `radar.py` sait lire des flux RSS/Atom et repérer les mots-clés automobiles et les annonces de véhicules en panne ou accidentés. **Aucune source d'annonces n'est encore intégrée par défaut** : il ne faut pas considérer le robot comme opérationnel tant qu'un flux autorisé n'a pas été ajouté.

## Secrets à configurer dans GitHub

Dans Settings → Secrets and variables → Actions → New repository secret, ajouter :

- `RSS_FEEDS` : URL(s) complètes des flux RSS/Atom autorisés, séparées par des virgules.
- `SMTP_HOST` : serveur SMTP du fournisseur de messagerie.
- `SMTP_PORT` : généralement `587` pour STARTTLS (vérifier auprès du fournisseur).
- `SMTP_USER` : identifiant SMTP.
- `SMTP_PASSWORD` : mot de passe d'application ou secret SMTP.
- `ALERT_EMAIL` : adresse destinataire des alertes.

Ne jamais inscrire les mots de passe, jetons ou clés dans un fichier du dépôt. Ne pas utiliser un flux dont les conditions interdisent l'accès automatisé.

## Lancer un test

Dans l'onglet Actions du dépôt, choisir « Radar Véhicules », puis « Run workflow ». Vérifier le journal du job « scan ». Sans flux configuré, le programme affichera qu'aucun flux n'est configuré ; ce message signifie que le test s'est exécuté, pas que la recherche d'annonces fonctionne.

## Limites

- Le programme actuel ne réalise pas de scraping de sites d'annonces et ne dispose pas encore de connecteurs spécifiques aux plateformes françaises.
- Les alertes e-mail ne fonctionneront qu'après configuration des secrets SMTP.
- Les alertes directement dans ChatGPT ne sont pas mises en place par ce workflow.
