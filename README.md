# Portail StamPLC pour Home Assistant

Pilote un portail à deux vantaux commandé par un M5Stack StamPLC, par HTTP sur le réseau local. Le firmware correspondant n'est pas public.

> **Sans photocellule, rien ne détecte une personne dans le passage.** Fermer uniquement avec le portail en vue. Ne pas fermer depuis un horaire ou une absence.

## Installation

1. HACS → menu ⋮ → Dépôts personnalisés → `https://github.com/dgageot/ha-portail`, type « Intégration ».
2. Télécharger « Portail StamPLC », puis redémarrer Home Assistant.
3. Paramètres → Appareils et services → Ajouter → « Portail StamPLC ». Saisir l'adresse de la carte et son code.

## Entités

| Entité | Rôle |
|---|---|
| Portail | ouvrir, fermer, arrêter les deux vantaux |
| Bouton unique | ouvre, arrête, puis ferme : pour un bouton Zigbee à une touche |
| Ouvrir le vantail gauche | passage à pied |

L'état est inconnu après un redémarrage de la carte, jusqu'à un mouvement complet.

## Fiabilité

Un ordre est répété pendant 2 s (5 s pour l'arrêt) tant que la carte ne répond pas. Son numéro empêche la carte de l'exécuter deux fois. Un ordre non confirmé affiche une erreur.
