import pygame
import random
import re
from typing import Literal
import requests
from io import BytesIO
from paths import IMAGES_DIR

IMAGE_CACHE_DIR = IMAGES_DIR / "cache" / "pokemon"
IMAGE_CACHE_DIR.mkdir(parents=True, exist_ok=True)

p_type = Literal["Plante", "Eau", "Feu", "Electrik", "Normal", "Combat", "Psy", "Insecte", "Roche", "Sol", "Spectre", "Glace", "Acier", "Dragon", "Ténèbres", "Fée"]

class Pokemon:
    def __init__(self, name, id, level, p_type, hp, attack, defense, speed, image_path, evolutionStageRequired=1, base_stats=None):
        self.name = name
        self.id = id
        self.level = level
        self.p_type = p_type
        self.hp = hp
        self.attack = attack
        self.defense = defense
        self.speed = speed
        self.image_path = image_path
        self._cached_image = None  # Cache pour l'image
        self.exp = 0
        self.exp_to_next = self._compute_exp_to_next()
        self.evolutionStageRequired = evolutionStageRequired
        # Conserver les stats de base pour calculer la croissance
        self.base_stats = base_stats or {"hp": 50, "attack": 50, "defense": 50, "speed": 50}

    def level_up(self):
        """Monte d'un niveau, augmente les stats et retourne les gains."""
        self.level += 1

        # Gains de stats fixes : 2-4 PV, 1-2 pour les autres stats
        hp_gain = random.randint(2, 4)
        attack_gain = random.randint(1, 2)
        defense_gain = random.randint(1, 2)
        speed_gain = random.randint(1, 2)

        self.hp += hp_gain
        self.attack += attack_gain
        self.defense += defense_gain
        self.speed += speed_gain

        # Conserver l'XP excédentaire pour le niveau suivant
        exp_overflow = self.exp
        self.exp_to_next = self._compute_exp_to_next()
        self.exp = exp_overflow

        gains = {
            "level": self.level,
            "hp": hp_gain,
            "attack": attack_gain,
            "defense": defense_gain,
            "speed": speed_gain,
        }

        # Trace terminal pour debug
        print(f"[LEVEL UP] {self.name} -> niveau {self.level} | PV +{hp_gain} Att +{attack_gain} Def +{defense_gain} Vit +{speed_gain}")
        print(f"[STATS] HP: {self.hp} | Attaque: {self.attack} | Défense: {self.defense} | Vitesse: {self.speed}")

        return gains

    def _compute_exp_to_next(self):
        return int(self.level * self.level * 5 + 20)

    def gain_exp(self, amount):
        """Ajoute de l'XP, gère les montées de niveau et renvoie les gains de stats par niveau."""
        level_gains = []
        self.exp += amount

        while self.exp >= self.exp_to_next:
            self.exp -= self.exp_to_next
            gains = self.level_up()
            level_gains.append(gains)

        return level_gains

    def _load_image(self):
        """Charge l'image depuis un chemin local ou une URL (avec cache)."""
        # Retourner l'image en cache si déjà chargée
        if self._cached_image is not None:
            return self._cached_image
        
        try:
            # Vérifier si c'est une URL
            if self.image_path.startswith(('http://', 'https://')):
                safe_name = re.sub(r"[^a-zA-Z0-9_-]", "_", self.name.lower())
                file_name = f"{self.id}_{safe_name}.png" if self.id else f"{safe_name}.png"
                cache_path = IMAGE_CACHE_DIR / file_name
                
                if cache_path.exists():
                    image = pygame.image.load(str(cache_path))
                else:
                    # Télécharger l'image depuis l'URL
                    response = requests.get(self.image_path, timeout=5)
                    response.raise_for_status()
                    content = response.content
                    # Sauvegarder dans le cache disque
                    with open(cache_path, "wb") as f:
                        f.write(content)
                    image = pygame.image.load(BytesIO(content))
            else:
                # Charger depuis le système de fichiers local
                image = pygame.image.load(self.image_path)
            
            # Mettre en cache
            self._cached_image = image
            return image
        except Exception as e:
            print(f"Erreur lors du chargement de l'image pour {self.name}: {e}")
            # Retourner une surface vide en cas d'erreur
            return pygame.Surface((96, 96))

    def draw(self, surface, position, max_size=(96, 96), flip=False):
        """Dessine le Pokémon en conservant le ratio d'aspect."""
        # Charger l'image (URL ou fichier local)
        image = self._load_image()
        
        max_width, max_height = max_size
        
        # Récupère la taille originale
        original_width, original_height = image.get_size()
        
        # Calcule le ratio pour conserver les proportions
        ratio = min(max_width / original_width, max_height / original_height)
        new_width = int(original_width * ratio)
        new_height = int(original_height * ratio)
        
        # Redimensionne avec meilleure qualité
        image = pygame.transform.smoothscale(image, (new_width, new_height))
        if flip:
            image = pygame.transform.flip(image, True, False)
        
        surface.blit(image, position)