# Listes basées sur les FAIBLESSES et RÉSISTANCES du DÉFENSEUR
# weaknessByType[défenseur] -> types d'attaque qui font x2
weaknessByType = {
    "Plante": ["Feu", "Glace", "Poison", "Vol", "Insecte"],
    "Eau": ["Electrik", "Plante"],
    "Feu": ["Eau", "Roche", "Sol"],
    "Electrik": ["Sol"],
    "Normal": ["Combat"],
    "Combat": ["Psy", "Vol", "Fée"],
    "Psy": ["Insecte", "Spectre", "Ténèbres"],
    "Insecte": ["Feu", "Vol", "Roche"],
    "Roche": ["Eau", "Plante", "Combat", "Sol", "Acier"],
    "Sol": ["Eau", "Glace", "Plante"],
    "Spectre": ["Spectre", "Ténèbres"],
    "Glace": ["Feu", "Combat", "Roche", "Acier"],
    "Acier": ["Feu", "Combat", "Sol"],
    "Dragon": ["Glace", "Dragon", "Fée"],
    "Ténèbres": ["Combat", "Insecte", "Fée"],
    "Fée": ["Poison", "Acier"]
}

# resistByType[défenseur] -> types d'attaque qui font x0.5
resistByType = {
    "Plante": ["Eau", "Plante", "Electrik", "Sol"],
    "Eau": ["Feu", "Eau", "Glace", "Acier"],
    "Feu": ["Feu", "Plante", "Glace", "Insecte", "Acier", "Fée"],
    "Electrik": ["Electrik", "Vol", "Acier"],
    "Normal": [],
    "Combat": ["Insecte", "Roche", "Ténèbres"],
    "Psy": ["Psy", "Combat"],
    "Insecte": ["Plante", "Combat", "Sol"],
    "Roche": ["Normal", "Feu", "Poison", "Vol"],
    "Sol": ["Poison", "Roche"],
    "Spectre": ["Poison", "Insecte"],
    "Glace": ["Glace"],
    "Acier": ["Normal", "Plante", "Glace", "Vol", "Psy", "Insecte", "Roche", "Dragon", "Fée", "Acier"],
    "Dragon": ["Feu", "Eau", "Plante", "Electrik"],
    "Ténèbres": ["Ténèbres", "Spectre"],
    "Fée": ["Combat", "Insecte", "Ténèbres"]
}

# immunitiesByType[défenseur] -> types d'attaque qui ne peuvent pas toucher
immunitiesByType = {
    "Spectre": ["Normal", "Combat"],
    "Normal": ["Spectre"],
    "Sol": ["Electrik"],
    "Vol": ["Sol"],
    "Acier": ["Poison"],
    "Fée": ["Dragon"],
    "Ténèbres": ["Psy"],
}

def get_damage_multiplier(attack_type, defender_types):
    """Calcule le multiplicateur de dégâts basé sur le type d'attaque et les types du défenseur."""
    multiplier = 1.0
    weak_count = 0
    resist_count = 0
    
    for d_type in defender_types:
        # Immunités d'abord (x0)
        if attack_type in immunitiesByType.get(d_type, []):
            print(f"[DEBUG] {attack_type} vs {d_type} : IMMUNISÉ (x0)" )
            return 0.0
        
        # Faiblesses (x2)
        if attack_type in weaknessByType.get(d_type, []):
            multiplier *= 2.0
            weak_count += 1
            print(f"[DEBUG] {attack_type} vs {d_type} : SUPER EFFICACE (x2) - Multiplicateur actuel: {multiplier}")
        # Résistances (x0.5)
        elif attack_type in resistByType.get(d_type, []):
            multiplier *= 0.5
            resist_count += 1
            print(f"[DEBUG] {attack_type} vs {d_type} : PAS TRÈS EFFICACE (x0.5) - Multiplicateur actuel: {multiplier}")
        else:
            print(f"[DEBUG] {attack_type} vs {d_type} : NEUTRE (x1) - Multiplicateur actuel: {multiplier}")
    
    # Messages de debug pour les combinaisons
    if weak_count == 2:
        print(f"[DEBUG] ⚡ DOUBLE FAIBLESSE ! Les deux types sont faibles contre {attack_type} (x4)")
    elif resist_count == 2:
        print(f"[DEBUG] 🛡️ DOUBLE RÉSISTANCE ! Les deux types résistent à {attack_type} (x0.25)")
    elif weak_count == 1 and resist_count == 1:
        print(f"[DEBUG] ⚖️ COMPENSATION ! Un type faible + un type résistant = efficacité normale (x1)")
    
    print(f"[DEBUG] Multiplicateur final: {multiplier}")
    return multiplier