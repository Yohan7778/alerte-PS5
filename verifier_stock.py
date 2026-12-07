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
import time
import urllib.error
import urllib.parse
import urllib.request

URL = "https://direct.playstation.com/fr-fr/buy-consoles/certified-refurbished-playstation5-console-model-group-slim"
NOM = "PS5 Slim avec lecteur reconditionnee"
# Statuts schema.org qui veulent dire "on ne peut pas acheter". Tout autre statut declenche l'alerte
# (InStock, PreOrder, BackOrder, LimitedAvailability, PreSale...), meme un mot qu'on n'aurait pas prevu.
INDISPO = ("OutOfStock", "SoldOut", "Discontinued")


def lire_page() -> tuple[int, str, str]:
    """Renvoie (code HTTP, adresse finale, contenu). Les erreurs HTTP sont renvoyees, pas levees."""
    req = urllib.request.Request(
        URL,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
            "Accept-Language": "fr-FR,fr;q=0.9",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.geturl(), r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.geturl() or URL, e.read().decode("utf-8", errors="replace")


def file_attente(adresse: str, page: str) -> bool:
    """Sony met une file d'attente Queue-it devant le site lors des reassorts (forte affluence)."""
    hors_sony = urllib.parse.urlparse(adresse).hostname or ""
    if "queue" in hors_sony or not hors_sony.endswith("playstation.com"):
        return True
    return bool(re.search(r"queue-?it", page, re.I)) and "schema.org/" not in page


def statut(html: str) -> str:
    """Renvoie le statut schema.org (ex. 'OutOfStock') ou '' si introuvable."""
    trouves = set(re.findall(r'availability\\?":\\?"https?://schema\.org/(\w+)', html))
    dispo = [s for s in trouves if s not in INDISPO]
    if dispo:
        return dispo[0]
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

    # Jusqu'a 3 essais : Sony ralentit ou bloque parfois une visite isolee (erreur passagere).
    for essai in range(1, 4):
        try:
            code, adresse, page = lire_page()
        except Exception as e:  # coupure reseau, delai depasse...
            print(f"Essai {essai} : erreur de connexion ({e})")
            time.sleep(15)
            continue

        if file_attente(adresse, page):
            print(f"File d'attente Sony active ({adresse}) : reassort probable.")
            notifier("File d'attente PlayStation !", "Sony a active sa file d'attente : un réassort est probable. Va sur le site et reste dans la file.")
            return 0

        s = statut(page)
        print(f"Essai {essai} (HTTP {code}) : {NOM} : {s or 'statut introuvable'}")
        if s and s not in INDISPO:
            notifier("PS5 DISPO !", f"{NOM} : {s}. Fonce, touche pour ouvrir la page Sony.")
            return 0
        if s:
            return 0
        if code == 200 and essai == 3:
            # Page chargee normalement 3 fois mais sans le champ : Sony a modifie sa page, le robot est a corriger.
            print("Champ 'availability' introuvable sur une page normale : page modifiee, robot a corriger.", file=sys.stderr)
            return 1
        time.sleep(15)

    # Blocages ou erreurs passageres a chaque essai : pas de mail, le controle suivant reessaiera.
    print("Page Sony inaccessible pour l'instant (erreur passagere), on reessaiera au prochain controle.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
