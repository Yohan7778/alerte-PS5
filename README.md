# Alerte PS5 Slim reconditionnée (avec lecteur)

Toutes les 5 min, un robot GitHub (gratuit, tourne même PC éteint, sans Claude) lit la fiche Sony
et t'envoie une notification sur ton téléphone via **ntfy** dès que la console passe en stock.

Page surveillée : https://direct.playstation.com/fr-fr/buy-consoles/certified-refurbished-playstation5-console-model-group-slim

## Installation (15 min, une seule fois)

1. **Téléphone** : installe l'app **ntfy** (Play Store ou App Store), touche "+" et abonne-toi au canal
   `ps5-yohan-03043769ddc5` (serveur par défaut ntfy.sh). Ne partage pas ce nom : quiconque le connaît peut t'envoyer des notifs.
2. **GitHub** (github.com, compte Yohan7778) : "New repository", nom `alerte-ps5`, **Public** (sinon les minutes gratuites ne suffisent pas), coche "Add a README".
3. Dans le dépôt : "Add file" > "Upload files", glisse `verifier_stock.py`. Puis "Add file" > "Create new file",
   nom `.github/workflows/verifier.yml`, colle le contenu du fichier du même nom, "Commit".
4. "Settings" > "Secrets and variables" > "Actions" > "New repository secret" : nom `NTFY_TOPIC`, valeur `ps5-yohan-03043769ddc5`.
5. Onglet "Actions" > "Verifier stock PS5" > "Run workflow" : le run doit être vert et afficher `OutOfStock`.

Test de la notification depuis le PC (PowerShell, dans ce dossier) :
```
$env:NTFY_TOPIC="ps5-yohan-03043769ddc5"; $env:TEST="1"; python verifier_stock.py
```

## À savoir
- GitHub retarde parfois les tâches planifiées : en pratique un contrôle toutes les 5 à 15 min.
- Si un run est rouge (page Sony modifiée ou robot bloqué), GitHub t'envoie un mail : redis-le à Claude ou corrige le motif dans `statut()`.
- Après 60 jours sans activité sur le dépôt, GitHub met la tâche en pause (mail d'avertissement, bouton pour réactiver).
- Une fois la console achetée : "Actions" > "Verifier stock PS5" > "..." > "Disable workflow".
- Les réassorts partent vite : reste connecté à ton compte PlayStation sur le téléphone, adresse et paiement déjà enregistrés.
