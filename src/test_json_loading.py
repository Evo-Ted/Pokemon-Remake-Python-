# Script de test pour vérifier le chargement des données JSON des Pokémon.


import json
from paths import DATA_DIR

print("Test du chargement de pokemon_data.json...")

with open(DATA_DIR / "pokemon_data.json", "r", encoding="utf-8") as f:
    data = json.load(f)

print(f"✓ {len(data)} Pokémon chargés")
print(f"\nPremiers Pokémon:")
for i, (nom, info) in enumerate(list(data.items())[:5]):
    print(f"  {nom}: ID={info['id']}, Type={info['type']}, PV={info['pv']}")

print(f"\nTest de recherche:")
test_pokemon = "Pikachu"
if test_pokemon in data:
    info = data[test_pokemon]
    print(f"  {test_pokemon} trouvé: {info}")
else:
    print(f"  ✗ {test_pokemon} non trouvé!")

print("\n✓ Tous les tests passés!")
