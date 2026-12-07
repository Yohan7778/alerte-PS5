"""Surveille le stock de la PS5 Slim avec lecteur reconditionnee sur direct.playstation.com (France).

Lit le champ "availability" (schema.org) de la fiche produit :
  - OutOfStock  -> rien
  - InStock / PreOrder / LimitedAvailability -> notification sur le telephone via ntfy.sh

Variables d'environnement :
  NTFY_TOPIC  nom du canal ntfy (secret, a choisir long et unique). Sans lui : simple affichage.
  TEST=1      envoie une notification de test, quel que soit le stock.

Aucune dependance : Python 3.9+ standard.
"""

import os
import re
import sys
import urllib.request

URL = "https://direct.playstation.com/fr-fr/buy-consoles/certified-refurbished-playstation5-console-model-group-slim"
NOM = "PS5 Slim avec lecteur reconditionnee"
DISPO = ("InStock", "PreOrder", "LimitedAvailability", "OnlineOnly")


def lire_page() -> str:
    req = urllib.request.Request(
        URL,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
            "Accept-Language": "fr-FR,fr;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.geturl() + "\n" + r.read().decode("utf-8", errors="replace")


def file_attente(page: str) -> bool:
    """Sony met une file d'attente Queue-it devant le site lors des reassorts (forte affluence)."""
    return bool(re.search(r"queue-?it", page, re.I)) and "schema.org/" not in page


def statut(html: str) -> str:
    """Renvoie le statut schema.org (ex. 'OutOfStock') ou '' si introuvable."""
    trouves = set(re.findall(r'availability\\?":\\?"https?://schema\.org/(\w+)', html))
    if any(s in DISPO for s in trouves):
        return next(s for s in trouves if s in DISPO)
    return trouves.pop() if trouves else ""


def notifier(titre: str, message: str, urgent: bool = True) -> None:
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic:
        print("(pas de NTFY_TOPIC, notification non envoyee)")
        return
    req = urllib.request.Request(
        f"https://ntfy.sh/{topic}",
        data=message.encode("utf-8"),
        headers={
            "Title": titre.encode("utf-8"),
            "Priority": "urgent" if urgent else "default",
            "Tags": "video_game",
            "Click": URL,
        },
    )
    urllib.request.urlopen(req, timeout=30)


def main() -> int:
    if os.environ.get("TEST") == "1":
        notifier("Test alerte PS5", "Si tu lis ceci, les alertes marchent. Touche pour ouvrir la page Sony.", urgent=False)
        print("Notification de test envoyee.")
        return 0

    page = lire_page()
    if file_attente(page):
        print("File d'attente Sony active (Queue-it) : reassort probable.")
        notifier("File d'attente PlayStation !", "Sony a active sa file d'attente : un réassort est probable. Va sur le site et reste dans la file.")
        return 0

    s = statut(page)
    print(f"{NOM} : {s or 'statut introuvable'}")

    if s in DISPO:
        notifier("PS5 DISPO !", f"{NOM} : {s}. Fonce, touche pour ouvrir la page Sony.")
        return 0
    if not s:
        # La page a change ou Sony bloque : on echoue pour que GitHub l'affiche (et envoie un mail).
        print("Champ 'availability' introuvable : page modifiee ou acces bloque.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
