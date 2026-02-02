#!/usr/bin/env python
# -*- coding: utf-8 -*-

# Script de test pour vérifier la récupération des attaques en français.

from pokedex import get_move_details, get_pokemon_moves_by_level

print("=" * 60)
print("Test de récupération des attaques en français")
print("=" * 60)

# Test 1: Récupération des détails d'une attaque
print("\n1. Test de get_move_details():")
print("-" * 40)
test_moves = ["tackle", "vine-whip", "solar-beam", "flamethrower", "hydro-pump"]
for move_name in test_moves:
    details = get_move_details(move_name)
    print(f"  {move_name:15} -> {details['name_fr']:20} (Type: {details['type']})")

# Test 2: Récupération des attaques d'un Pokémon
print("\n2. Test de get_pokemon_moves_by_level():")
print("-" * 40)
test_pokemon = [("Vipélierre", 10), ("Pikachu", 20), ("Tiplouf", 15)]
for poke_name, level in test_pokemon:
    print(f"\n  {poke_name} (niveau {level}):")
    moves = get_pokemon_moves_by_level(poke_name, level)
    if moves:
        for i, move in enumerate(moves[-4:], 1):  # Les 4 dernières
            print(f"    {i}. {move['name_fr']:20} (Type: {move['type']:10}, Niv: {move['level']:2})")
    else:
        print("    Aucune capacité trouvée")

print("\n" + "=" * 60)
print("Test terminé !")
print("=" * 60)
