# Système de Combat - Documentation

## Types d'Attaques

### 1. Attaques Offensives (Physical/Special)
Infligent des dégâts à l'adversaire.

**Formule de dégâts :**
```
dégâts = ((2 × niveau / 5 + 2) × puissance × attaque_modifiée / défense_modifiée) / 50 + 2
dégâts × multiplicateur_type × facteur_aléatoire (0.85-1.0) × critique (1.0 ou 1.5)
```

**Exemples :**
- Charge (Tackle)
- Fouet Lianes (Vine Whip)
- Lance-Flammes (Flamethrower)
- Surf

### 2. Attaques de Statut
Ne font pas de dégâts mais modifient les stats ou soignent.

#### A. Buffs (augmentent les stats du lanceur)
- **Danse-Lames** (Swords Dance) : +2 Attaque
- **Mur de Fer** (Iron Defense) : +2 Défense
- **Hâte** (Agility) : +2 Vitesse

#### B. Debuffs (diminuent les stats de l'adversaire)
- **Groz'Yeux** (Leer) : -1 Défense
- **Rugissement** (Growl) : -1 Attaque

#### C. Soins
- **Synthèse** (Synthesis) : Restaure 50% HP
- **Repos** (Rest) : Restaure 100% HP
- **Giga-Sangsue** (Giga Drain) : Vole HP à l'adversaire

## Modificateurs de Stats

### Système de Stages (-6 à +6)
Chaque stage multiplie la stat :
- **+1** : ×1.5
- **+2** : ×2.0
- **+3** : ×2.5
- **+4** : ×3.0
- **+5** : ×3.5
- **+6** : ×4.0 (maximum)

- **-1** : ×0.67
- **-2** : ×0.5
- **-3** : ×0.4
- **-4** : ×0.33
- **-5** : ×0.29
- **-6** : ×0.25 (minimum)

### Stats Modifiables
- **Attaque** : Affecte les dégâts infligés
- **Défense** : Réduit les dégâts reçus
- **Vitesse** : Détermine qui attaque en premier (à implémenter)

### Réinitialisation
Les modificateurs de stats sont **réinitialisés à 0** :
- Au début de chaque combat
- Quand un Pokémon est KO
- Après la fin du combat

## Efficacité des Types

### Super Efficace (×2.0)
- Feu → Plante, Glace, Insecte, Acier
- Eau → Feu, Sol, Roche
- Plante → Eau, Sol, Roche
- Électrique → Eau, Vol

### Pas Très Efficace (×0.5)
- Feu → Eau, Roche, Dragon
- Eau → Plante, Dragon
- Plante → Feu, Vol, Poison, Insecte
- Électrique → Plante, Dragon

### Neutre (×1.0)
Toutes les autres combinaisons

## Points de Pouvoir (PP)

Chaque attaque a un nombre limité d'utilisations :
- **5-10 PP** : Attaques très puissantes (niveau 51+)
- **15-20 PP** : Attaques puissantes (niveau 36-50)
- **25-35 PP** : Attaques moyennes (niveau 11-35)
- **35-40 PP** : Attaques de base (niveau 1-10)

Les attaques sans PP ne peuvent plus être utilisées jusqu'à la fin du combat.

## Coups Critiques

**Probabilité** : 10% par attaque

**Effet** : ×1.5 dégâts

Les coups critiques **ignorent les modificateurs de stats négatifs** de l'attaquant et positifs du défenseur (à implémenter).

## Stratégies de Combat

### 1. Buff avant d'attaquer
```
Tour 1: Danse-Lames (+2 Attaque)
Tour 2: Attaque offensive → Dégâts ×2.0
```

### 2. Debuff l'adversaire
```
Tour 1: Groz'Yeux (-1 Défense adverse)
Tour 2: Attaque offensive → Plus de dégâts
```

### 3. Tank et soin
```
Tour 1: Mur de Fer (+2 Défense)
Tour 2: Synthèse (récupère 50% HP)
Tour 3: Attaque
```

### 4. Attaques rapides
Utiliser la vitesse modifiée pour frapper en premier (à implémenter).

## Exemples de Combos

### Combo Offensif
1. Danse-Lames (Attaque +2)
2. Danse-Lames (Attaque +4)
3. Tranche (Slash) → Dégâts ×3.0

### Combo Défensif
1. Mur de Fer (Défense +2)
2. Synthèse (Soin 50%)
3. Tank les attaques
4. Contre-attaque

### Combo Mixte
1. Groz'Yeux (Défense adverse -1)
2. Hâte (Vitesse +2)
3. Attaque en premier avec bonus de dégâts

## Messages de Combat

### Buffs
- "Attaque de [Pokémon] augmente !"
- "Défense de [Pokémon] augmente !"
- "Vitesse de [Pokémon] augmente !"

### Debuffs
- "Attaque de [Pokémon] baisse !"
- "Défense de [Pokémon] baisse !"
- "Vitesse de [Pokémon] baisse !"

### Soins
- "[Pokémon] récupère X HP !"

### Efficacité
- "C'est super efficace !" (×2.0)
- "Ce n'est pas très efficace..." (×0.5)

### Critiques
- "Coup critique ! X dégâts"

## À Implémenter

- [ ] Ordre d'attaque basé sur la vitesse modifiée
- [ ] Statuts (paralysie, empoisonnement, brûlure, gel, sommeil)
- [ ] Capacités multi-cibles
- [ ] Capacités à priorité (Quick Attack, etc.)
- [ ] Talents de Pokémon (abilities)
- [ ] Objets utilisables en combat (Potions, etc.)
- [ ] Changement de Pokémon en combat
- [ ] Météo et terrain
