import pygame
import math
from utils import TextBox
from battle_logic import calculate_move_pp, calculate_move_power
from paths import IMAGES_DIR

BALL_CACHE_DIR = IMAGES_DIR / "cache" / "balls"
BALL_CACHE_DIR.mkdir(parents=True, exist_ok=True)


class FadingScreen:
    """Animation de fondu vers/depuis le noir avec texte de chargement."""
    def __init__(self, display_surf, width=640, height=480):
        self._display_surf = display_surf
        self.width = width
        self.height = height
        self.alpha = 0  # Opacité du noir (0 = transparent, 255 = opaque)
        self.fade_speed = 5  # Vitesse du fondu
        self.fade_in = True  # True = fondu vers le noir, False = fondu depuis le noir
        self.loading_text = "Chargement..."
        self.is_complete = False

    def start_fade_in(self):
        """Démarre un fondu vers le noir."""
        self.fade_in = True
        self.alpha = 0
        self.is_complete = False

    def start_fade_out(self):
        """Démarre un fondu depuis le noir."""
        self.fade_in = False
        self.alpha = 255
        self.is_complete = False

    def update(self):
        """Met à jour l'animation du fondu."""
        if self.fade_in:
            self.alpha += self.fade_speed
            if self.alpha >= 255:
                self.alpha = 255
                self.is_complete = True
        else:
            self.alpha -= self.fade_speed
            if self.alpha <= 0:
                self.alpha = 0
                self.is_complete = True

    def draw(self):
        """Dessine l'animation de fondu."""
        # Créer une surface noire semi-transparente
        fade_surface = pygame.Surface((self.width, self.height))
        fade_surface.fill((0, 0, 0))
        fade_surface.set_alpha(self.alpha)
        self._display_surf.blit(fade_surface, (0, 0))
        
        # Afficher le texte de chargement si le fondu est complet (écran noir)
        if self.alpha > 200:
            loading = TextBox((0, 0, self.width, self.height), text=self.loading_text, text_color=(255, 255, 255), font_size=36)
            loading.drawCenter(self._display_surf, self.height // 2)

class LearnMoveScreen:
    """Pop-up pour apprendre une nouvelle capacité lors d'une montée de niveau."""
    def __init__(self, display_surf, width=640, height=480):
        self._display_surf = display_surf
        self.width = width
        self.height = height
        self.pokemon_name = ""
        self.new_move = None
        self.current_moves = []
        self.selected_slot = None  # Index de la capacité à remplacer ou None pour ignorer
        self.is_active = False
        self.show_replace_menu = False

    def open(self, pokemon_name, new_move, current_moves):
        """Ouvre le pop-up avec les données de la nouvelle capacité."""
        self.pokemon_name = pokemon_name
        self.new_move = new_move
        self.current_moves = current_moves
        self.selected_slot = None
        self.show_replace_menu = False
        self.is_active = True

    def close(self):
        """Ferme le pop-up."""
        self.is_active = False
        self.new_move = None
        self.selected_slot = None

    def move_selection(self, direction):
        """Navigue dans les capacités à remplacer."""
        if self.show_replace_menu:
            if direction == "down":
                if self.selected_slot is None:
                    self.selected_slot = 0
                elif self.selected_slot < len(self.current_moves) - 1:
                    self.selected_slot += 1
            elif direction == "up":
                if self.selected_slot is None:
                    self.selected_slot = None
                elif self.selected_slot > 0:
                    self.selected_slot -= 1

    def add_move(self, new_move):
        """Ajoute une nouvelle capacité au Pokémon."""
        if len(self.current_moves) < 4:
            max_pp = calculate_move_pp(new_move["level"])
            power = calculate_move_power(new_move["level"])
            
            self.current_moves.append({
                "name": new_move["name"],
                "name_fr": new_move["name_fr"],
                "type": new_move["type"],
                "damage_class": new_move["damage_class"],
                "stat_changes": new_move["stat_changes"],
                "heal_percent": new_move["heal_percent"],
                "level": new_move["level"],
                "power": power,
                "pp": max_pp,
                "max_pp": max_pp
            })

    def draw(self):
        """Dessine le pop-up."""
        if not self.is_active:
            return

        # Fond semi-transparent
        overlay = pygame.Surface((self.width, self.height))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(180)
        self._display_surf.blit(overlay, (0, 0))

        # Dimensions du pop-up
        popup_width = 320
        popup_height = 220
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2

        # Fond blanc du pop-up
        popup_bg = pygame.Surface((popup_width, popup_height))
        popup_bg.fill((240, 240, 240))
        self._display_surf.blit(popup_bg, (popup_x, popup_y))

        # Bordure du pop-up
        pygame.draw.rect(self._display_surf, (50, 50, 50), (popup_x, popup_y, popup_width, popup_height), 3)

        # Font pour le texte
        font_large = pygame.font.Font(None, 20)
        font_normal = pygame.font.Font(None, 16)
        font_small = pygame.font.Font(None, 12)

        y_offset = popup_y + 15

        if not self.show_replace_menu:
            # État initial : demander si on veut apprendre la capacité
            title = font_large.render(f"{self.pokemon_name} veut apprendre...", True, (0, 0, 0))
            self._display_surf.blit(title, (popup_x + 15, y_offset))
            y_offset += 30

            # Afficher la nouvelle capacité
            move_text = font_normal.render(f"{self.new_move['name_fr']}", True, (0, 100, 200))
            self._display_surf.blit(move_text, (popup_x + 25, y_offset))
            
            power_text = font_small.render(f"Puis: {self.new_move.get('power', 0)} | PP: {calculate_move_pp(self.new_move['level'])}", True, (100, 100, 100))
            self._display_surf.blit(power_text, (popup_x + 25, y_offset + 22))
            
            type_text = font_small.render(f"Type: {self.new_move['type']}", True, (100, 100, 100))
            self._display_surf.blit(type_text, (popup_x + 25, y_offset + 40))

            y_offset += 70

            # Instructions
            instruction = font_small.render("Accepter (Y) ou Refuser (N)?", True, (50, 50, 50))
            self._display_surf.blit(instruction, (popup_x + 25, y_offset))
        else:
            # État de remplacement : choisir quelle capacité remplacer
            title = font_large.render("Quelle capacité remplacer?", True, (0, 0, 0))
            self._display_surf.blit(title, (popup_x + 20, y_offset))
            y_offset += 35

            # Afficher les capacités actuelles
            for i, move in enumerate(self.current_moves):
                color = (200, 0, 0) if i == self.selected_slot else (0, 0, 0)
                move_name = move.get("name_fr", move["name"])
                move_text = font_normal.render(f"{'> ' if i == self.selected_slot else '  '}{move_name}", True, color)
                self._display_surf.blit(move_text, (popup_x + 30, y_offset))
                y_offset += 25

            y_offset += 10

            # Instructions
            instruction = font_small.render("ENTREE: Remplacer | ECHAP: Annuler", True, (50, 50, 50))
            self._display_surf.blit(instruction, (popup_x + 20, y_offset))

class CaptureAnimation:
    """Gère l'animation de la pokéball lors d'une capture."""
    def __init__(self):
        self.animation_active = False
        self.animation_time = 0
        self.vibrations = 0  # Nombre de vibrations (1, 2 ou 3)
        self.success = False  # True si capture réussie
        self.captured_pokemon = None  # Données du pokémon capturé
        self.pokeball_image = None  # Image de la pokéball
        self.ball_type = "Pokéball"
        self.ball_images = {}
        self.pokeball_persist = False  # Conserver la pokéball affichée après capture
        self.vibration_period = 45  # frames par vibration (plus grand = plus lent)
        self.pause_between_vibrations = 30  # frames de pause entre chaque vibration (0.5s à 60fps)
        self.max_rotation = 15  # Angle de rotation max en degrés

    def start(self, vibrations=1, ball_type="Pokéball"):
        """Lance l'animation de pokéball."""
        self.animation_active = True
        self.animation_time = 0
        self.vibrations = vibrations
        self.vibration_period = 45
        self.ball_type = ball_type

        ball_key = ball_type
        # Tenter de charger l'image pokéball depuis PokéAPI si pas déjà chargée
        if ball_key in self.ball_images:
            self.pokeball_image = self.ball_images[ball_key]
            return
        try:
            import requests
            from io import BytesIO
            ball_slug_map = {
                "Pokéball": "poke-ball",
                "Superball": "great-ball",
                "Hyperball": "ultra-ball",
                "Masterball": "master-ball",
            }
            slug = ball_slug_map.get(ball_type, "poke-ball")
            cache_path = BALL_CACHE_DIR / f"{slug}.png"
            
            if cache_path.exists():
                self.pokeball_image = pygame.image.load(str(cache_path))
                self.ball_images[ball_key] = self.pokeball_image
                return

            response = requests.get(f"https://pokeapi.co/api/v2/item/{slug}", timeout=5)
            if response.status_code == 200:
                item_data = response.json()
                img_url = item_data.get("sprites", {}).get("default")
                if img_url:
                    img_response = requests.get(img_url, timeout=5)
                    content = img_response.content
                    with open(cache_path, "wb") as f:
                        f.write(content)
                    self.pokeball_image = pygame.image.load(BytesIO(content))
                    self.ball_images[ball_key] = self.pokeball_image
        except Exception as e:
            print(f"Erreur chargement image pokéball : {e}")
            # Créer une pokéball simple (cercle rouge/blanc)
            self.pokeball_image = pygame.Surface((40, 40))
            pygame.draw.circle(self.pokeball_image, (200, 0, 0), (20, 20), 20)
            pygame.draw.circle(self.pokeball_image, (255, 255, 255), (20, 20), 16)
            pygame.draw.circle(self.pokeball_image, (0, 0, 0), (20, 20), 12)
            self.ball_images[ball_key] = self.pokeball_image

    def update(self):
        """Met à jour l'animation de pokéball (appelée chaque frame)."""
        if not self.animation_active:
            return
        
        self.animation_time += 1
        # Durée totale = (vibration + pause) pour chaque vibration, sauf pas de pause après la dernière
        total_duration = self.vibration_period * max(1, self.vibrations) + self.pause_between_vibrations * max(0, self.vibrations - 1)

        if self.animation_time >= total_duration:
            self.animation_active = False
            # Ne persister la pokéball que si la capture est réussie
            self.pokeball_persist = self.success
            return True  # Animation terminée
        return False

    def draw(self, display_surf, x, y):
        """Dessine l'animation de pokéball avec rotation de tremblement autour du point d'attache."""
        if not self.animation_active and not self.pokeball_persist:
            return
        
        # Calcul de la rotation en tremblement (gauche-droite) avec pauses entre vibrations
        rotation = 0
        if self.animation_active:
            # Déterminer dans quel cycle (vibration + pause) on se trouve
            cycle_length = self.vibration_period + self.pause_between_vibrations
            position_in_cycle = self.animation_time % cycle_length
            
            # Appliquer la rotation seulement pendant la vibration, pas pendant la pause
            if position_in_cycle < self.vibration_period:
                progress = position_in_cycle / self.vibration_period
                # Mouvement de rotation sinusoïdal : gauche (-max) -> droite (+max) -> gauche
                # Pour chaque vibration : oscillation complète gauche-droite-gauche (2*pi pour cycle complet)
                rotation = self.max_rotation * math.sin(progress * 2 * math.pi)
        
        # Point d'attache : bas center de la pokéball (40, 80)
        anchor_x = x + 40
        anchor_y = y + 80
        
        if self.pokeball_image:
            # Redimensionner l'image
            ball_img = pygame.transform.scale(self.pokeball_image, (80, 80))
            # Appliquer la rotation autour du centre, puis repositionner pour que le point d'attache reste fixe
            rotated_img = pygame.transform.rotate(ball_img, rotation)
            rotated_rect = rotated_img.get_rect(center=(anchor_x, anchor_y))
            display_surf.blit(rotated_img, rotated_rect)
        else:
            # Pokéball simple en rouge/blanc avec rotation
            ball_surface = pygame.Surface((80, 80))
            ball_surface.fill((205, 205, 205))  # Fond transparent
            ball_surface.set_colorkey((205, 205, 205))  # Rendre le fond transparent
            pygame.draw.circle(ball_surface, (200, 0, 0), (40, 40), 40)
            pygame.draw.circle(ball_surface, (255, 255, 255), (40, 40), 36)
            pygame.draw.line(ball_surface, (0, 0, 0), (0, 40), (80, 40), 6)
            
            rotated_img = pygame.transform.rotate(ball_surface, rotation)
            rotated_rect = rotated_img.get_rect(center=(anchor_x, anchor_y))
            display_surf.blit(rotated_img, rotated_rect)

    def reset(self):
        """Réinitialise l'animation."""
        self.animation_active = False
        self.animation_time = 0
        self.vibrations = 0
        self.success = False
        self.captured_pokemon = None
        self.pokeball_persist = False

class AttackAnimation:
    """Gère l'animation d'une attaque : le pokémon se déplace et tourne."""
    def __init__(self):
        self.is_active = False
        self.animation_time = 0
        self.duration = 30  # Durée de l'animation en frames (~60 fps)
        self.is_player_attack = True  # True si c'est l'attaque du joueur
        
        # Position et rotation
        self.movement_distance = 20  # Distance de déplacement
        self.rotation_angle = 15  # Angle de rotation en degrés

    def start(self, is_player_attack=True):
        """Lance l'animation d'attaque."""
        self.is_active = True
        self.animation_time = 0
        self.is_player_attack = is_player_attack

    def update(self):
        """Met à jour l'animation."""
        if not self.is_active:
            return False
        
        self.animation_time += 1
        
        if self.animation_time >= self.duration:
            self.is_active = False
            return True  # Animation terminée
        return False

    def get_offset(self):
        """Retourne le décalage de position pour l'animation."""
        # Aller vers la droite/gauche et revenir
        progress = self.animation_time / self.duration
        
        # Mouvement sinusoïdal : aller et revenir
        if progress < 0.5:
            # Première moitié : accélération
            movement = self.movement_distance * (progress * 2)
        else:
            # Deuxième moitié : décélération
            movement = self.movement_distance * ((1 - progress) * 2)
        
        # Inverser la direction selon le pokémon
        if not self.is_player_attack:
            movement = -movement
        
        return movement

    def get_rotation(self):
        """Retourne l'angle de rotation pour l'animation."""
        progress = self.animation_time / self.duration
        
        # Rotation sinusoïdale
        if progress < 0.5:
            rotation = self.rotation_angle * (progress * 2)
        else:
            rotation = self.rotation_angle * ((1 - progress) * 2)
        
        # Pokémon du joueur tourne dans le sens horaire (négatif)
        # Pokémon adverse tourne dans le sens anti-horaire (positif)
        if self.is_player_attack:
            rotation = -rotation  # Joueur : sens horaire (négatif)
        # else : adversaire : sens anti-horaire (positif, pas d'inversion)
        
        return rotation

    def reset(self):
        """Réinitialise l'animation."""
        self.is_active = False
        self.animation_time = 0
