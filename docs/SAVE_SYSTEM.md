# Système de Sauvegarde - Guide d'Utilisation

## Description générale

Le jeu dispose maintenant d'un système de sauvegarde complet avec gestion de 3 profils différents. Les données sont stockées en JSON dans le dossier `saves/`.

## Comment ça marche

### 1. **Au démarrage du jeu**
Vous arrivez directement sur l'écran de sélection de profils affichant 3 slots :
- Les profils existants avec leurs informations (Starter, niveau, argent, équipe)
- Les slots vides avec l'option "[NOUVEAU JEU]"

### 2. **Créer un nouveau profil**
1. Sélectionnez un slot vide avec les flèches Haut/Bas
2. Appuyez sur **Entrée**
3. Le profil sera créé automatiquement avec le nom "Profil 1", "Profil 2" ou "Profil 3"
4. Vous accédez à l'écran de sélection du starter
5. Une fois le starter choisi, le profil est automatiquement sauvegardé

### 3. **Charger un profil existant**
1. Sélectionnez le profil existant avec les flèches Haut/Bas
2. Appuyez sur **Entrée**
3. Vos données sont chargées et vous êtes ramené au menu principal

### 4. **Supprimer un profil**
1. Sélectionnez le profil à supprimer
2. Appuyez sur **Suppr** (touche Delete)
3. Confirmation 1 : Appuyez sur **Y** pour confirmer la première fois
4. Confirmation 2 : Appuyez sur **Y** à nouveau pour être sûr
5. Le profil est supprimé définitivement

### 5. **Sauvegarder ses progrès**
Les données sont sauvegardées automatiquement :
- Après chaque achat à la boutique
- Après chaque combat (victoire ou défaite)
- Après chaque capture de Pokémon
- Après chaque changement d'équipe

## Structure des fichiers de sauvegarde

Les profils sont stockés dans `saves/` avec la structure JSON suivante :

```json
{
  "profile": "Profil 1",
  "money": 1500,
  "inventory": {
    "Pokéball": 3,
    "Potion": 2
  },
  "equipe": [
    {
      "name": "Vipélierre",
      "level": 15,
      "hp": 45,
      "attack": 50,
      "defense": 48,
      "speed": 45,
      "exp": 250,
      "exp_to_next": 100
    }
  ]
}
```

## Touches du clavier

| Touche | Action |
|--------|--------|
| Haut/Bas | Naviguer entre les profils |
| Entrée | Sélectionner/Charger profil |
| Suppr | Supprimer un profil |
| Y | Confirmer une action |
| N | Annuler une action |
| Échap | Quitter le jeu |

## Fonctionnalités principales

✅ **3 profils simultanés** - Jusqu'à 3 parties différentes en parallèle
✅ **Sauvegarde automatique** - Vos progrès sont toujours sauvegardés
✅ **Double confirmation** - Avant de supprimer, pour éviter les accidents
✅ **Informations du profil** - Voir le starter, le niveau, l'argent et l'équipe
✅ **Format JSON** - Facile à éditer manuellement si besoin

## Fichiers modifiés/créés

- **save_manager.py** - Nouveau fichier de gestion des sauvegardesa
- **screen.py** - Nouvel écran ProfileScreen
- **main.py** - Intégration du système dans la boucle principale
- **player.py** - Aucun changement majeur

## Améliorations futures possibles

- Système de noms personnalisés pour les profils
- Export/Import de profils
- Sauvegarde dans le cloud
- Historique des sauvegardes (sauvegarde et chargement)
