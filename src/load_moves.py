# Script pour charger les capacités des Pokémon via l'API et générer le fichier JSON correspondant.

from pokedex import load_all_pokemon_moves

if __name__ == "__main__":
    print("=" * 60)
    print("CHARGEMENT DES CAPACITÉS DES POKÉMONS")
    print("=" * 60)
    print()
    
    all_moves = load_all_pokemon_moves()
    
    print()
    print("=" * 60)
    print("TERMINÉ !")
    print("=" * 60)
    print()
    print("Le fichier 'pokemon_moves.json' a été créé.")
    print("Vous pouvez maintenant utiliser get_pokemon_moves() dans votre code.")
