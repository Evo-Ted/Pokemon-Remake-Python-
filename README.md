# Pokémon Remake

Un jeu Pokémon créé avec Python et Pygame, inspiré des jeux classiques de la série.

## 📋 Prérequis

- Python 3.13 de préférence (pas Python 3.14 car pas encore pris en charge)
- Pygame 2.6.0 ou supérieur
- Bibliothèque `requests` pour télécharger les sprites depuis PokeAPI
- Bibliothèque `pyperclip` (importée mais optionnelle)

## 🚀 Installation

1. Clonez ce dépôt :
```bash
git clone https://github.com/Evo-Ted/Pokemon-Remake-Python-.git
cd PokemonRemake
```

2. Installez les dépendances :
```bash
pip install pygame requests pyperclip
```

3. Lancez le jeu :
```bash
python src/main.py
```

## 🎮 Comment jouer

### Démarrage
- Sélectionnez ou créez un profil de sauvegarde
- Choisissez votre Pokémon de départ parmi 3 options

### Contrôles
- **Flèches directionnelles** : Navigation dans les menus
- **Entrée** : Valider une sélection
- **Échap** : Annuler / Retour (sauf changement forcé après K.O.)

### Menu principal
- **Pokémon Sauvage** : Rencontre un Pokémon sauvage avec niveau adapté à votre équipe
- **Pokémon Aléatoire** : Combat contre un Pokémon totalement aléatoire (niveau 1-100)
- **Équipe** : Gérez vos Pokémon et changez l'ordre
- **Boutique** : Achetez des objets (Pokéballs, Potions, Rappels, Multi-Exp)
- **Inventaire** : Consultez vos objets et vendez-les

### Combats
1. **Attaquer** : Utilisez une capacité (4 maximum par Pokémon)
2. **Pokémon** : Changez de Pokémon actif
3. **Sac** : Utilisez des objets (Pokéballs, Potions, Rappels)
4. **Fuir** : Quittez le combat (restaure toute l'équipe)

### Mécaniques importantes
- **Système d'XP** : Tous les Pokémon de l'équipe gagnent 50% de l'XP du combat
- **Multi-Exp** : Objet permanent qui augmente l'XP de 30% pour toute l'équipe
- **Évolutions** : Les Pokémon évoluent automatiquement en atteignant le bon niveau
- **Apprentissage de capacités** : Apprenez de nouvelles capacités à chaque montée de niveau
- **Rappel** : Réanime un Pokémon K.O. avec 50% de ses PV
- **Capture** : Différentes Pokéballs avec des taux de capture variables
- **Changement forcé** : Si votre Pokémon est K.O., vous devez en choisir un autre (pas d'annulation)

## ⚡ Fonctionnalités

### Système de combat
- Combat au tour par tour
- Calcul de dégâts basé sur les stats (Attaque, Défense, Type)
- Multiplicateurs de type (Super efficace, Peu efficace, Sans effet)
- Animations d'attaque et de capture
- Gestion des PP (Points de Pouvoir) pour chaque capacité
- Capacités de soin et de modification de stats

### Gestion d'équipe
- Jusqu'à 6 Pokémon dans l'équipe
- Changement de Pokémon en combat
- Persistance des PV et PP entre les combats
- Menu de relâchement si l'équipe est pleine après capture

### Système de sauvegarde
- 3 profils de sauvegarde disponibles
- Sauvegarde automatique après chaque combat
- Persistance de l'argent, l'inventaire et l'équipe
- Système de suppression de profil avec double confirmation

### Boutique et inventaire
- Achat d'objets avec l'argent gagné en combat
- Vente d'objets à 50% du prix d'achat
- Filtrage des objets en combat (seulement objets de combat)
- Multi-Exp permanent pour booster l'XP

### Interface
- Fenêtre redimensionnable (maintient le ratio 4:3)
- Animations fluides (60 FPS)
- Menu d'apprentissage de capacités interactif
- Logs de combat détaillés
- Affichage des stats et informations des Pokémon

## 📁 Structure du projet

```
PokemonRemake/
├── src/                    # Code source
│   ├── main.py            # Point d'entrée principal
│   ├── screen.py          # Écrans et interface de combat
│   ├── pokemon.py         # Classe Pokémon
│   ├── pokedex.py         # Base de données des Pokémon
│   ├── player.py          # Gestion du joueur
│   ├── items.py           # Effets des objets
│   ├── battle_logic.py    # Logique de combat
│   ├── animation.py       # Animations (capture, attaques)
│   ├── save_manager.py    # Système de sauvegarde
│   ├── utils.py           # Fonctions utilitaires
│   ├── infoType.py        # Tableaux de types et multiplicateurs
│   └── paths.py           # Gestion des chemins de fichiers
├── data/                   # Données JSON
│   ├── pokemon_data.json
│   └── pokemon_moves.json
├── assets/                 # Ressources
│   ├── images/            # Images et sprites
│   └── music/             # Musiques (non implémentées)
├── cache/                  # Cache des sprites téléchargés
├── saves/                  # Fichiers de sauvegarde
├── docs/                   # Documentation
│   ├── COMBAT_SYSTEM.md
│   └── SAVE_SYSTEM.md
└── README.md              # Ce fichier
```

## 🎨 Crédits

- **Sprites Pokémon** : [PokéAPI](https://pokeapi.co/)
- **Sprites Pokéballs** : [PokéAPI](https://pokeapi.co/)
- **Données Pokémon** : Base de données personnalisée avec 111+ Pokémon

## 🐛 Problèmes connus

- Les sprites sont téléchargés à la demande (nécessite une connexion internet la première fois)
- Certains Pokémon peuvent avoir des sprites manquants (fallback à une image par défaut)

## 📝 Licence

Ce projet est à but éducatif. Pokémon et tous les noms associés sont des marques déposées de Nintendo/Game Freak/Creatures Inc.

## 🤝 Contribution

Les contributions sont les bienvenues ! N'hésitez pas à ouvrir une issue ou une pull request.
