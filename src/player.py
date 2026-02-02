import pygame

class Player:
    def __init__ (self, image_path, equipe, profile):
        self.image = pygame.image.load(image_path) if image_path else None
        self.equipe = equipe
        self.profile = profile
        # CT: mapping item -> move data (pour CT spécifiques)
        self.ct_moves = {}
        # Inventaire: clé -> quantité. None signifie quantité illimitée (pour tests)
        self.inventory = {
            "Pokéball": 3,
            "Masterball": 10,
        }
        # Argent du joueur
        self.money = 500

    def add_pokemon(self, pokemon_dict):
        self.equipe.append(pokemon_dict)

    # INVENTAIRE UTILITAIRES
    def add_item(self, item_name, qty=1):
        if item_name in self.inventory and self.inventory[item_name] is None:
            return
        self.inventory[item_name] = self.inventory.get(item_name, 0) + qty

    def remove_item(self, item_name, qty=1):
        """Retire des items; si None (infini) ne diminue pas."""
        if item_name not in self.inventory:
            return False
        if self.inventory[item_name] is None:
            return True
        self.inventory[item_name] = max(0, self.inventory[item_name] - qty)
        return True

    def get_item_count(self, item_name):
        return self.inventory.get(item_name, 0)

    def draw(self, surface, position):
        if self.image:
            surface.blit(self.image, position)