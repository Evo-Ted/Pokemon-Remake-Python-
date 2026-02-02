"""
Logique de combat pour le jeu Pokémon Remake.
Contient tous les calculs et mécaniques de combat.
"""
import random
from infoType import get_damage_multiplier


def calculate_move_pp(learn_level):
    """Calcule les PP max d'une capacité selon son niveau d'apprentissage.
    Les capacités apprises tôt (niveau bas) ont plus de PP.
    Les capacités apprises tard (niveau haut) sont plus rares/puissantes, donc moins de PP.
    PP varie de 5 à 40.
    """
    if learn_level == 0:  # Capacités spéciales (TM/CT)
        return 15
    elif learn_level <= 10:
        return 35  # Capacités de base
    elif learn_level <= 20:
        return 25
    elif learn_level <= 35:
        return 20
    elif learn_level <= 50:
        return 15
    else:
        return 10  # Capacités très puissantes de haut niveau

def calculate_move_power(learn_level):
    """Calcule la puissance de base d'une capacité selon son niveau d'apprentissage.
    Les capacités apprises tard sont plus puissantes.
    Puissance varie de 40 à 120.
    """
    if learn_level == 0:  # Capacités spéciales
        return 80
    elif learn_level <= 10:
        return 45  # Capacités de base faibles
    elif learn_level <= 20:
        return 60
    elif learn_level <= 35:
        return 75
    elif learn_level <= 50:
        return 90
    else:
        return 110  # Capacités très puissantes

def get_modified_stat(base_stat, modifier):
    """Calcule la stat modifiée avec le modificateur (-6 à +6).
    Chaque niveau multiplie ou divise par 1.5."""
    if modifier > 0:
        return int(base_stat * (1 + modifier * 0.5))
    elif modifier < 0:
        return int(base_stat / (1 + abs(modifier) * 0.5))
    return base_stat

def calculate_damage(attacker, defender, move, attacker_stat_mods, defender_stat_mods):
    """Calcule les dégâts d'une attaque.
    
    Args:
        attacker: Pokémon attaquant
        defender: Pokémon défenseur
        move: Dictionnaire de la capacité utilisée
        attacker_stat_mods: Modificateurs de stats de l'attaquant
        defender_stat_mods: Modificateurs de stats du défenseur
    
    Returns:
        tuple: (damage, critical, effectiveness_msg)
    """
    damage_class = move.get("damage_class", "physical")
    
    # Les attaques de statut ne font pas de dégâts
    if damage_class == "status":
        return 0, False, ""
    
    # Calcul des dégâts basé sur la formule Pokémon simplifiée et adaptée
    level_factor = (2 * attacker.level / 5 + 2)
    
    # Récupérer les stats modifiées
    attacker_attack = get_modified_stat(attacker.attack, attacker_stat_mods["attack"])
    defender_defense = get_modified_stat(defender.defense, defender_stat_mods["defense"])
    
    # Formule adaptée pour de petites stats : moins de division pour garder des dégâts significatifs
    attack_defense_ratio = attacker_attack / max(1, defender_defense)
    base_damage = (level_factor * move["power"] * attack_defense_ratio) / 20 + 2
    
    # Multiplicateur de type (efficacité)
    move_type = move.get("type", "Normal")
    defender_types = defender.p_type if isinstance(defender.p_type, list) else [defender.p_type]
    
    # Debug : afficher les informations dans le terminal
    move_name = move.get("name_fr", move["name"].replace("-", " ").title())
    print(f"\n{'='*60}")
    print(f"ATTAQUE: {move_name}")
    print(f"Attaquant: {attacker.name} (Niveau {attacker.level})")
    print(f"Défenseur: {defender.name} (Type(s): {', '.join(defender_types)})")
    print(f"Type de l'attaque: {move_type}")
    print(f"Puissance de base: {move['power']}")
    print(f"Attaque de {attacker.name}: {attacker_attack} | Défense de {defender.name}: {defender_defense}")
    print(f"-" * 60)
    
    type_multiplier = get_damage_multiplier(move_type, defender_types)
    print(f"-" * 60)
    print(f"Dégâts de base: {int(base_damage)}")
    print(f"Après multiplicateur de type (x{type_multiplier}): {int(base_damage * type_multiplier)}")
    print(f"{'='*60}\n")
    
    # Multiplicateur de variation aléatoire (85% à 100%)
    random_factor = random.uniform(0.85, 1.0)
    
    # Bonus de critique (10% de chance de faire 1.5x dégâts)
    critical = random.random() < 0.1
    critical_multiplier = 1.5 if critical else 1.0
    
    damage = int(base_damage * type_multiplier * random_factor * critical_multiplier)
    damage = max(1, damage) if type_multiplier > 0 else 0  # 0 dégât si immunisé
    
    # Message d'efficacité selon le multiplicateur
    effectiveness_msg = ""
    if type_multiplier == 0.0:
        effectiveness_msg = "Ça n'affecte pas l'adversaire..."
    elif type_multiplier > 1.0:
        effectiveness_msg = "C'est super efficace !"
    elif type_multiplier < 1.0:
        effectiveness_msg = "Ce n'est pas très efficace..."
    
    return damage, critical, effectiveness_msg

def apply_status_move(move, attacker_stat_mods, defender_stat_mods, heal_attacker_callback=None):
    """Applique les effets d'une capacité de statut (buff/debuff/soin).
    
    Args:
        move: Dictionnaire de la capacité
        attacker_stat_mods: Modificateurs de stats de l'attaquant
        defender_stat_mods: Modificateurs de stats du défenseur
        heal_attacker_callback: Fonction à appeler pour soigner l'attaquant (si applicable)
    
    Returns:
        list: Messages à afficher
    """
    messages = []
    
    # Soin
    if move.get("heal_percent", 0) > 0 and heal_attacker_callback:
        heal_amount = heal_attacker_callback(move["heal_percent"])
        if heal_amount > 0:
            messages.append(f"Récupère {heal_amount} HP !")
    
    # Changements de stats
    stat_changes = move.get("stat_changes", [])
    stat_map = {"attack": "Attaque", "defense": "Défense", "speed": "Vitesse"}
    
    for stat_change in stat_changes:
        stat_name = stat_change.get("stat", {}).get("name", "")
        change_amount = stat_change.get("change", 0)
        
        if stat_name in ["attack", "defense", "speed"]:
            # Déterminer si c'est un buff (cible soi) ou debuff (cible adversaire)
            target_is_self = change_amount > 0
            
            if target_is_self:
                # Buff sur l'attaquant
                attacker_stat_mods[stat_name] = max(-6, min(6, attacker_stat_mods[stat_name] + change_amount))
                if change_amount > 0:
                    messages.append(f"{stat_map[stat_name]} augmente !")
                else:
                    messages.append(f"{stat_map[stat_name]} baisse !")
            else:
                # Debuff sur le défenseur
                defender_stat_mods[stat_name] = max(-6, min(6, defender_stat_mods[stat_name] - abs(change_amount)))
                messages.append(f"{stat_map[stat_name]} de l'adversaire baisse !")
    
    return messages

def choose_wild_move(available_moves):
    """Choisit une capacité intelligemment : priorise les attaques de dégâts.
    
    Args:
        available_moves: Liste des capacités du Pokémon sauvage
    
    Returns:
        dict: La capacité choisie, ou None si aucune disponible
    """
    # Filtrer les capacités avec des PP disponibles
    usable_moves = [move for move in available_moves if move["pp"] > 0]
    
    if not usable_moves:
        return None
    
    # Séparer les attaques de dégâts et les attaques de statut
    damage_moves = [move for move in usable_moves if move.get("damage_class", "status") != "status"]
    status_moves = [move for move in usable_moves if move.get("damage_class", "status") == "status"]
    
    # Prioriser les attaques de dégâts si disponibles
    if damage_moves:
        return random.choice(damage_moves)
    else:
        # Sinon utiliser les attaques de statut
        return random.choice(usable_moves)
