import random


def apply_item_effect(battle, item_name):
    """Applique l'effet d'un item dans le contexte d'un combat.

    Args:
        battle: instance de `BattleScreen` (ou objet possédant les mêmes attributs/méthodes)
        item_name: nom de l'item utilisé

    Retourne (used, capture_success) où:
        - used: True si l'utilisation a produit un effet
        - capture_success: True si c'est une capture réussie (pour terminer le combat)
    """
    if not hasattr(battle, "player") or not battle.player:
        return False, False

    # POTION : soigne le pokémon actif de 20 HP (ou jusqu'au max)
    if item_name == "Potion":
        heal_amount = 20
        old_hp = int(battle.player_current_hp)
        battle.player_current_hp = min(battle.player_current_hp + heal_amount, battle.player_pokemon.hp)
        healed = int(battle.player_current_hp) - old_hp
        if healed > 0:
            battle.add_to_log(f"{battle.player_pokemon.name} utilise Potion !")
            battle.add_to_log(f"{battle.player_pokemon.name} récupère {healed} HP !")
            return True, False
        else:
            battle.add_to_log("Ça n'a aucun effet...")
            return False, False

    # POTION SUPER : soigne le pokémon actif de 50 HP (ou jusqu'au max)
    if item_name == "Potion Super":
        heal_amount = 50
        old_hp = int(battle.player_current_hp)
        battle.player_current_hp = min(battle.player_current_hp + heal_amount, battle.player_pokemon.hp)
        healed = int(battle.player_current_hp) - old_hp
        if healed > 0:
            battle.add_to_log(f"{battle.player_pokemon.name} utilise Potion Super !")
            battle.add_to_log(f"{battle.player_pokemon.name} récupère {healed} HP !")
            return True, False
        else:
            battle.add_to_log("Ça n'a aucun effet...")
            return False, False

    # POTION MAX : soigne complètement le pokémon actif
    if item_name == "Potion Max":
        heal_amount = battle.player_pokemon.hp - int(battle.player_current_hp)
        if heal_amount > 0:
            battle.player_current_hp = battle.player_pokemon.hp
            battle.add_to_log(f"{battle.player_pokemon.name} utilise Potion Max !")
            battle.add_to_log(f"{battle.player_pokemon.name} est entièrement guéri !")
            return True, False
        else:
            battle.add_to_log("Ça n'a aucun effet...")
            return False, False

    # RAPPEL : géré via sélection de Pokémon en combat
    if item_name == "Rappel":
        battle.add_to_log("Choisissez un Pokémon à ranimer.")
        return False, False

    # Pokéballs : tentative de capture avec différents taux
    if item_name in ("Pokéball", "PokeBall", "Poke ball", "Superball", "Hyperball", "Masterball"):
        if not hasattr(battle, "wild_pokemon") or not battle.wild_pokemon:
            return False, False
        
        battle.add_to_log(f"{item_name} lancée !")
        
        # Déterminer le taux de capture selon le type de pokéball
        ratio = battle.wild_current_hp / max(1, battle.wild_pokemon.hp)
        
        if item_name == "Masterball":
            success_chance = 1.0  # 100% de capture garantie
        elif item_name == "Hyperball":
            success_chance = max(0.1, 1.5 * (1 - ratio))
        elif item_name == "Superball":
            success_chance = max(0.05, 1.2 * (1 - ratio))
        else:  # Pokéball standard
            success_chance = max(0.05, 0.9 * (1 - ratio))
        
        roll = random.random()
        
        if roll < success_chance:
            # Capture réussie (vibration 3 fois)
            battle.capture_success = True
            battle.start_capture_animation(vibrations=3, ball_type=item_name)
            captured = {
                "name": battle.wild_pokemon.name,
                "level": battle.wild_pokemon.level,
                "hp": battle.wild_pokemon.hp,
                "attack": battle.wild_pokemon.attack,
                "defense": battle.wild_pokemon.defense,
                "speed": battle.wild_pokemon.speed,
                "image_path": battle.wild_pokemon.image_path,
                "exp": battle.wild_pokemon.exp,
                "exp_to_next": battle.wild_pokemon.exp_to_next,
                "current_hp": int(battle.wild_current_hp),
            }
            battle.captured_pokemon = captured
            return True, True
        else:
            # Capture échouée (vibration 1 ou 2 fois)
            battle.capture_success = False
            battle.start_capture_animation(vibrations=random.randint(1, 2), ball_type=item_name)
            battle.add_to_log("La capture a échoué...")
            return True, False

    # MULTI-EXP : Objet permanent, ne peut pas être utilisé en combat
    if item_name == "Multi-Exp":
        battle.add_to_log("Le Multi-Exp est un objet permanent !")
        return False, False

    # Item inconnu
    battle.add_to_log("Rien ne se passe...")
    return False, False
