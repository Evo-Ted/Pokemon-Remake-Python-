import pygame
from utils import TextBox, TitreJeu
from pokemon import Pokemon
from pokedex import create_pokemon, list_species, POKEMON_DATA, get_pokemon_moves_by_level
from infoType import get_damage_multiplier
import random
import threading
import pygame.time
from paths import DATA_DIR
from battle_logic import (
    calculate_move_pp, calculate_move_power, get_modified_stat,
    calculate_damage, apply_status_move, choose_wild_move
)
from animation import FadingScreen, LearnMoveScreen, CaptureAnimation, AttackAnimation

# Groupes d'espèces utilitaires
LEGENDARY_POKEMON = {
    "Arceus", "Shaymin", "Kyogre", "Reshiram", "Zekrom", "Koraidon",
    "Mewtwo", "Genesect", "Diancie", "Groudon", "Giratina",
    "Artikodin", "Dialga", "Zygarde", "Yveltal", "Xerneas",
}

# Quelques espèces sans évolution à éviter en tout début de partie
NON_EVOLVING = {"Mimiqui"}


def exp_multiplier_for_species(species_name: str) -> float:
    """Retourne un multiplicateur d'XP selon la rareté/étape d'évolution."""
    evo_req = POKEMON_DATA.get(species_name, {}).get("evolutionStageRequired", 1)
    if species_name in LEGENDARY_POKEMON:
        return 3.0
    if evo_req >= 30:
        return 2.0
    if evo_req >= 16:
        return 1.5
    return 1.0

class Screen:
    def __init__(self, display_surf, width=640, height=480):
        self._display_surf = display_surf
        self.width = width
        self.height = height

    def draw(self):
        background_color = (205, 205, 205)
        self._display_surf.fill(background_color)

class NothingScreen(Screen):
    def __init__(self, display_surf, width=640, height=480):
        super().__init__(display_surf, width, height)

    def draw(self):
        background_color = (205, 205, 205)
        self._display_surf.fill(background_color)

class IntroScreen(Screen):
    def __init__(self, display_surf, width=640, height=480):
        super().__init__(display_surf, width, height)

    def draw(self):
        background_color = (205, 205, 205)
        self._display_surf.fill(background_color)
        titre = TitreJeu((0, 0, self.width, 100))
        titre.drawCenter(self._display_surf, 120)
        textIntro = TextBox((0, 100, self.width, 50), text="Appuyé sur un bouton pour commencer", text_color=(0,0,0), font_size=30)
        textIntro.drawCenter(self._display_surf, 360)

class StarterScreen(Screen):
    def __init__(self, display_surf, width=640, height=480):
        super().__init__(display_surf, width, height)
        self.selected_starter = None
        self.starterPlante = create_pokemon("Vipélierre", niveau=5)
        self.starterEau    = create_pokemon("Tiplouf", niveau=5)
        self.starterFeu    = create_pokemon("Feunnec", niveau=5)
        
        # Précharger les images des starters en parallèle
        print("Préchargement des images des starters...")
        threads = [
            threading.Thread(target=self.starterPlante._load_image),
            threading.Thread(target=self.starterEau._load_image),
            threading.Thread(target=self.starterFeu._load_image)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        print("Images préchargées !")

    def set_selected(self, starter):
        self.selected_starter = starter

    def draw(self):
        background_color = (255, 255, 255)
        self._display_surf.fill(background_color)
        textStarter = TextBox((0, 100, self.width, 50), text="Choisissez votre Pokémon de départ", text_color=(0,0,0), font_size=30)
        textStarter.drawCenter(self._display_surf, 360)
        if self.selected_starter is None:
            self.starterPlante.draw(self._display_surf, (100, 150), max_size=(96, 96))
            self.starterEau.draw(self._display_surf, (270, 150), max_size=(96, 96))
            self.starterFeu.draw(self._display_surf, (440, 150), max_size=(96, 96))
            textStarterPlante = TextBox((100, 250, 96, 30), text="Vipélierre [1]", text_color=(0,0,0), font_size=24)
            textStarterPlante.drawPos(self._display_surf, 100 + 48 - textStarterPlante.font.size("Vipélierre [1]")[0] // 2, 260)
            textStarterEau = TextBox((270, 250, 96, 30), text="Tiplouf [2]", text_color=(0,0,0), font_size=24)
            textStarterEau.drawPos(self._display_surf, 270 + 48 - textStarterEau.font.size("Tiplouf [2]")[0] // 2, 260)
            textStarterFeu = TextBox((440, 250, 96, 30), text="Feunnec [3]", text_color=(0,0,0), font_size=24)
            textStarterFeu.drawPos(self._display_surf, 440 + 48 - textStarterFeu.font.size("Feunnec [3]")[0] // 2, 260)
        else:
            self.areYouSure(self.selected_starter)

    def areYouSure(self, starter):
        if starter == "Vipélierre":
            self.starterPlante.draw(self._display_surf, (self.width//2 - 48, 150), max_size=(96, 96))
        elif starter == "Tiplouf":
            self.starterEau.draw(self._display_surf, (self.width//2 - 48, 150), max_size=(96, 96))
        elif starter == "Feunnec":
            self.starterFeu.draw(self._display_surf, (self.width//2 - 48, 150), max_size=(96, 96))       
        TextBox((0, 300, self.width, 50), text="Êtes-vous sûr de votre choix ? (Y/N)", text_color=(0,0,0), font_size=24).drawCenter(self._display_surf, 320)

class MenuScreen(Screen):
    def __init__(self, display_surf, width=640, height=480):
        super().__init__(display_surf, width, height)
        self.selected_option = 0
        self.options = [
            "Pokémon Sauvage",
            "Pokémon Aléatoire",
            "Équipe",
            "Boutique",
            "Inventaire"
        ]

    def set_selected(self, index):
        """Change l'option sélectionnée."""
        if 0 <= index < len(self.options):
            self.selected_option = index

    def move_selection_up(self):
        """Déplace la sélection vers le haut."""
        self.selected_option = (self.selected_option - 1) % len(self.options)

    def move_selection_down(self):
        """Déplace la sélection vers le bas."""
        self.selected_option = (self.selected_option + 1) % len(self.options)

    def get_selected_option(self):
        """Retourne l'option actuellement sélectionnée."""
        return self.options[self.selected_option]

    def draw(self):
        background_color = (220, 240, 255)
        self._display_surf.fill(background_color)
        
        # Titre
        titre = TextBox((0, 20, self.width, 60), text="Menu Principal", text_color=(0, 0, 0), font_size=40)
        titre.drawCenter(self._display_surf, 50)
        
        # Options du menu
        start_y = 110
        spacing = 58
        
        for i, option in enumerate(self.options):
            y_pos = start_y + i * spacing
            
            # Couleur différente pour l'option sélectionnée
            if i == self.selected_option:
                bg_color = (100, 150, 255)
                text_color = (255, 255, 255)
                prefix = "-> "
            else:
                bg_color = (200, 220, 255)
                text_color = (0, 0, 0)
                prefix = "  "
            
            # Dessiner un rectangle de fond pour l'option
            rect = pygame.Rect(80, y_pos - 5, 480, 50)
            pygame.draw.rect(self._display_surf, bg_color, rect, border_radius=10)
            pygame.draw.rect(self._display_surf, (0, 0, 0), rect, width=2, border_radius=10)
            
            # Texte de l'option (centré dans son rectangle)
            text_surf = pygame.font.Font(None, 28).render(prefix + option, True, text_color)
            text_x = rect.centerx - text_surf.get_width() // 2
            text_y = rect.centery - text_surf.get_height() // 2
            self._display_surf.blit(text_surf, (text_x, text_y))
        
        # Instructions en bas
        instructions = TextBox((0, 420, self.width, 30), text="Naviguer | Entrée: Sélectionner", text_color=(80, 80, 80), font_size=20)
        instructions.drawCenter(self._display_surf, 430)

class TeamScreen(Screen):
    def __init__(self, display_surf, width=640, height=480, player=None):
        super().__init__(display_surf, width, height)
        self.player = player
        self.selected_index = 0
        self.pending_swap = None  # index en attente pour swap en deux étapes

    def move_selection_up(self):
        if self.player and self.player.equipe:
            self.selected_index = (self.selected_index - 1) % len(self.player.equipe)

    def move_selection_down(self):
        if self.player and self.player.equipe:
            self.selected_index = (self.selected_index + 1) % len(self.player.equipe)

    def select_as_active(self):
        """Place le Pokémon sélectionné en tête d'équipe."""
        if not self.player or not self.player.equipe:
            return
        # Comportement en deux étapes : Entrée pour marquer le premier, Entrée pour choisir le second et échanger
        if self.pending_swap is None:
            # Marquer le Pokémon courant comme premier choix
            self.pending_swap = self.selected_index
            return
        else:
            # Si on sélectionne le même, on annule
            if self.pending_swap == self.selected_index:
                self.pending_swap = None
                return
            # Échanger les deux indices et réinitialiser
            i = self.pending_swap
            j = self.selected_index
            self.player.equipe[i], self.player.equipe[j] = self.player.equipe[j], self.player.equipe[i]
            self.pending_swap = None
            # Replacer le curseur sur l'élément échangé
            self.selected_index = j

    def draw(self):
        background_color = (225, 235, 245)
        self._display_surf.fill(background_color)

        title = TextBox((0, 10, self.width, 40), text="Équipe", text_color=(0, 0, 0), font_size=36)
        title.drawCenter(self._display_surf, 30)

        # Panneau liste équipe
        list_rect = pygame.Rect(30, 70, 260, 340)
        pygame.draw.rect(self._display_surf, (255, 255, 255), list_rect, border_radius=10)
        pygame.draw.rect(self._display_surf, (0, 0, 0), list_rect, width=2, border_radius=10)

        if not self.player or not self.player.equipe:
            empty_text = TextBox((0, 0, 200, 30), text="Aucun Pokémon", text_color=(80, 80, 80), font_size=20)
            empty_text.drawPos(self._display_surf, 60, 90)
        else:
            y = 90
            for i, p in enumerate(self.player.equipe):
                is_selected = i == self.selected_index
                is_pending = (self.pending_swap is not None and i == self.pending_swap)
                name = p.get("name", "?")
                level = p.get("level", 1)
                label = f"{name} (Niv. {level})"
                # Couleurs : sélection courante, sélection en attente, sinon neutre
                if is_selected:
                    bg = (80, 120, 200)
                    color = (255, 255, 255)
                elif is_pending:
                    bg = (100, 200, 120)
                    color = (0, 0, 0)
                else:
                    bg = (210, 220, 235)
                    color = (0, 0, 0)
                item_rect = pygame.Rect(40, y - 5, 240, 32)
                pygame.draw.rect(self._display_surf, bg, item_rect, border_radius=6)
                pygame.draw.rect(self._display_surf, (0, 0, 0), item_rect, width=1, border_radius=6)
                text = TextBox((0, 0, 240, 24), text=label, text_color=color, font_size=18)
                text.drawPos(self._display_surf, 48, y)
                y += 40

            # Détails du Pokémon sélectionné
            selected = self.player.equipe[self.selected_index]
            detail_rect = pygame.Rect(310, 70, 300, 340)
            pygame.draw.rect(self._display_surf, (255, 255, 255), detail_rect, border_radius=10)
            pygame.draw.rect(self._display_surf, (0, 0, 0), detail_rect, width=2, border_radius=10)

            name = selected.get("name", "?")
            level = selected.get("level", 1)
            stats_lines = [
                f"Nom: {name}",
                f"Niveau: {level}",
                f"PV: {selected.get('hp', 0)}",
                f"Att: {selected.get('attack', 0)}",
                f"Def: {selected.get('defense', 0)}",
                f"Vit: {selected.get('speed', 0)}",
            ]

            y = 85
            for line in stats_lines:
                TextBox((0, 0, 280, 20), text=line, text_color=(0, 0, 0), font_size=18).drawPos(self._display_surf, 325, y)
                y += 24

            # Capacités
            moves_title = TextBox((0, 0, 280, 20), text="Capacités:", text_color=(0, 0, 0), font_size=18)
            moves_title.drawPos(self._display_surf, 325, y + 10)
            y += 38

            moves = get_pokemon_moves_by_level(name, level)
            moves = moves[-4:] if len(moves) >= 4 else moves
            if not moves:
                TextBox((0, 0, 280, 20), text="Aucune", text_color=(80, 80, 80), font_size=16).drawPos(self._display_surf, 325, y)
            else:
                for mv in moves:
                    mv_name = mv.get("name_fr", mv.get("name", ""))
                    TextBox((0, 0, 280, 18), text=f"- {mv_name}", text_color=(0, 0, 0), font_size=16).drawPos(self._display_surf, 325, y)
                    y += 20

        instructions = TextBox(
            (0, 420, self.width, 30),
            text="Haut/Bas: Sélectionner | Entrée: Marquer -> Entrée: Échanger | Échap: Retour",
            text_color=(80, 80, 80),
            font_size=16,
        )
        instructions.drawCenter(self._display_surf, 435)
        
class PokemonSauvage(Screen):
    def __init__(self, display_surf, width=640, height=480, player=None):
        super().__init__(display_surf, width, height)
        self.wild_pokemon = None
        self.is_loading = False
        self.loading_complete = False
        self.player = player
        
        # Liste des Pokémons légendaires à éviter en début de partie
        self.legendary_pokemon = list(LEGENDARY_POKEMON)

    def calculate_team_strength(self):
        """Calcule la puissance moyenne de l'équipe du joueur."""
        if not self.player or not self.player.equipe:
            return 0

        total_strength = 0
        for pokemon in self.player.equipe:
            # Puissance = (HP + Attaque + Défense + Vitesse) * Niveau
            stats_total = pokemon.get("hp", 0) + pokemon.get("attack", 0) + pokemon.get("defense", 0) + pokemon.get("speed", 0)
            total_strength += stats_total * pokemon.get("level", 1)

        return total_strength / max(1, len(self.player.equipe))

    def get_average_team_level(self):
        """Calcule le niveau moyen de l'équipe du joueur."""
        if not self.player or not self.player.equipe:
            return 5  # Niveau par défaut si pas d'équipe
        
        total_level = sum(pokemon.get("level", 5) for pokemon in self.player.equipe)
        return total_level // len(self.player.equipe)

    def get_wild_pokemon_level(self):
        """Détermine le niveau du Pokémon sauvage basé sur l'équipe du joueur."""
        avg_level = self.get_average_team_level()
        team_strength = self.calculate_team_strength()
        # Niveau de base autour du niveau moyen de l'équipe (±1)
        min_level = max(2, avg_level - 1)
        max_level = max(min_level, avg_level + 1)

        # Bonus basé sur la puissance totale de l'équipe (tous les 1000 points = +1 niveau max)
        strength_bonus = int(team_strength // 1000)
        max_level += strength_bonus

        # Limiter le niveau maximum pour garder le jeu raisonnable
        max_level = min(max_level, 60)

        return random.randint(min_level, max_level)

    def get_valid_species_for_level(self, level):
        """Retourne une liste d'espèces valides pour un niveau donné."""
        species_list = list_species()

        if not self.can_encounter_legendary():
            species_list = [s for s in species_list if s not in self.legendary_pokemon]

        valid_species = []
        for species in species_list:
            pokemon_data = POKEMON_DATA.get(species)
            if pokemon_data:
                evolution_level = pokemon_data.get("evolutionStageRequired", 1)
                if level >= evolution_level:
                    valid_species.append(species)

        early_game = self.get_average_team_level() < 10
        if early_game:
            valid_species = [
                s for s in valid_species
                if POKEMON_DATA.get(s, {}).get("evolutionStageRequired", 1) < 25
                and s not in NON_EVOLVING
            ]

        if not valid_species:
            valid_species = [s for s in species_list if POKEMON_DATA.get(s, {}).get("evolutionStageRequired", 1) == 1]

        return valid_species or species_list

    def can_encounter_legendary(self):
        """Détermine si le joueur peut rencontrer des légendaires."""
        team_strength = self.calculate_team_strength()
        avg_level = self.get_average_team_level()
        
        # Autoriser les légendaires seulement si :
        # - Niveau moyen >= 30 ET puissance totale >= 5000
        return avg_level >= 30 and team_strength >= 5000

    def load_random_pokemon(self):
        """Charge un Pokémon aléatoire depuis le Pokédex."""
        self.is_loading = True
        self.loading_complete = False
        print("[DEBUG] load_random_pokemon() started")
        
        # Générer un niveau basé sur l'équipe du joueur
        random_level = self.get_wild_pokemon_level()
        print(f"[DEBUG] Random level: {random_level}")
        
        # Obtenir la liste des espèces disponibles
        species_list = list_species()
        print(f"[DEBUG] Total species: {len(species_list)}")
        
        # Filtrer les légendaires si le joueur n'est pas assez fort
        if not self.can_encounter_legendary():
            species_list = [s for s in species_list if s not in self.legendary_pokemon]
        
        # Filtrer les Pokémons dont le niveau d'évolution requis est supérieur au niveau généré
        valid_species = []
        for species in species_list:
            pokemon_data = POKEMON_DATA.get(species)
            if pokemon_data:
                evolution_level = pokemon_data.get("evolutionStageRequired", 1)
                # Ne garder que les Pokémons qui peuvent être à ce niveau
                if random_level >= evolution_level:
                    valid_species.append(species)

        # Début de partie : éviter les stades finaux ou espèces sans évolution
        early_game = self.get_average_team_level() < 10
        if early_game:
            valid_species = [
                s for s in valid_species
                if POKEMON_DATA.get(s, {}).get("evolutionStageRequired", 1) < 25
                and s not in NON_EVOLVING
            ]
        
        # Si aucun Pokémon valide, prendre tous les Pokémons de base (sans évolution requise)
        if not valid_species:
            valid_species = [s for s in species_list if POKEMON_DATA.get(s, {}).get("evolutionStageRequired", 1) == 1]

        # S'il n'y a toujours pas de Pokémon valide (cas très rare), prendre toute la liste
        if not valid_species:
            valid_species = species_list
        
        print(f"[DEBUG] Valid species for encounter: {len(valid_species)}")
        
        # Choisir un Pokémon aléatoire parmi les valides
        random_species = random.choice(valid_species)
        print(f"[DEBUG] Selected species: {random_species}")
        
        try:
            # Créer le Pokémon (cela charge aussi l'image depuis l'API)
            self.wild_pokemon = create_pokemon(random_species, niveau=random_level)
            print(f"[DEBUG] Pokemon created: {self.wild_pokemon}")
            evolution_req = POKEMON_DATA.get(random_species, {}).get("evolutionStageRequired", 1)
            print(f"Pokémon sauvage chargé : {random_species} niveau {random_level} (Évolution requise: {evolution_req}) - Niveau moyen équipe: {self.get_average_team_level()}, Puissance: {self.calculate_team_strength()}")
        except Exception as e:
            print(f"[DEBUG] Erreur lors du chargement du Pokémon : {e}")
            import traceback
            traceback.print_exc()
            # Fallback sur un Pokémon de base
            self.wild_pokemon = create_pokemon("Rattata", niveau=5)
        
        print(f"[DEBUG] wild_pokemon set to: {self.wild_pokemon}")
        self.loading_complete = True
        self.is_loading = False
        print(f"[DEBUG] loading_complete = True")

    def start_encounter(self):
        """Démarre une rencontre avec un Pokémon sauvage en arrière-plan."""
        # Lancer le chargement dans un thread séparé pour ne pas bloquer l'interface
        loading_thread = threading.Thread(target=self.load_random_pokemon)
        loading_thread.start()

    def draw(self):
        background_color = (150, 200, 150)
        self._display_surf.fill(background_color)
        
        if self.wild_pokemon:
            # Afficher le Pokémon sauvage
            self.wild_pokemon.draw(self._display_surf, (self.width // 2 - 64, 100), max_size=(128, 128))
            
            # Afficher les informations du Pokémon
            name_text = TextBox((0, 250, self.width, 40), text=f"{self.wild_pokemon.name} sauvage !", text_color=(0, 0, 0), font_size=32)
            name_text.drawCenter(self._display_surf, self.height // 2 + 20)
            
            level_text = TextBox((0, 290, self.width, 30), text=f"Niveau {self.wild_pokemon.level}", text_color=(0, 0, 0), font_size=24)
            level_text.drawCenter(self._display_surf, self.height // 2 + 60)
            
            # Instructions
            instructions = TextBox((0, 400, self.width, 30), text="Entrée: Combattre | Échap: Fuir", text_color=(80, 80, 80), font_size=20)
            instructions.drawCenter(self._display_surf, 420)

class BattleScreen(Screen):
    def __init__(self, display_surf, width=640, height=480, player=None):
        super().__init__(display_surf, width, height)
        self.player = player
        self.wild_pokemon = None
        self.player_pokemon = None
        self.switch_index = 0
        # Inventory menu
        self.inventory_items = []
        self.inventory_index = 0
        self.selected_action = 0
        self.actions = ["Attaquer", "Sac", "Pokémon", "Fuir"]
        self.battle_log = []
        self.max_log_lines = 4
        self.current_menu = "main"  # "main" ou "moves"
        self.player_moves = []
        self.wild_moves = []
        self.selected_move = 0
        self.player_current_hp = 0
        self.wild_current_hp = 0
        # Modificateurs de stats temporaires (buff/debuff)
        self.player_stat_mods = {"attack": 0, "defense": 0, "speed": 0}
        self.wild_stat_mods = {"attack": 0, "defense": 0, "speed": 0}
        # Messages de victoire
        self.victory_messages = []
        self.current_victory_message = 0
        self.waiting_for_input = False
        # Capacités refusées
        self.refused_moves = []
        # Capacités oubliées (remplacées)
        self.forgotten_moves = []
        # Animation de pokéball
        self.capture_animation = CaptureAnimation()
        # Animation d'attaque
        self.attack_animation = AttackAnimation()
        # Délai avant l'attaque de l'adversaire
        self.enemy_attack_delay = 0  # 0 = pas de délai, >0 = attendre ce nombre de frames
        self.enemy_attack_pending = False  # True si l'adversaire doit attaquer après le délai
        # Bonus Multi-Exp
        self.multi_exp_active = False  # Active un bonus d'XP de 30%
        # Capture avec équipe pleine
        self.release_index = 0
        self.captured_pending = None
        # Ciblage d'item en combat
        self.pending_item_target = None
        self.pending_item_target_requires_ko = False

    def start_battle(self, wild_pokemon):
        """Initialise le combat avec un Pokémon sauvage."""
        self.skip_enemy_attack_after_switch = False
        self.fainted_index = None
        self.forced_switch = False  # Flag pour forcer le changement de pokémon
        self.trainer_battle_active = False
        self.trainer_team = []
        self.pending_item_target = None
        self.pending_item_target_requires_ko = False
        self.wild_pokemon = wild_pokemon
        self.wild_current_hp = wild_pokemon.hp
        
        # Sélectionner le premier Pokémon de l'équipe du joueur
        if self.player and self.player.equipe:
            pokemon_data = self.player.equipe[0]
            overrides = {
                "pv": pokemon_data["hp"],
                "attaque": pokemon_data["attack"],
                "defense": pokemon_data["defense"],
                "vitesse": pokemon_data["speed"],
                "exp": pokemon_data.get("exp", 0),
            }
            saved_exp_to_next = pokemon_data.get("exp_to_next")
            if saved_exp_to_next is not None:
                overrides["exp_to_next"] = saved_exp_to_next

            self.player_pokemon = create_pokemon(
                pokemon_data["name"],
                niveau=pokemon_data["level"],
                use_raw_stats=True,
                **overrides,
            )
            saved_current_hp = pokemon_data.get("current_hp")
            if saved_current_hp is not None:
                self.player_current_hp = int(saved_current_hp)
            else:
                self.player_current_hp = self.player_pokemon.hp
            self.refused_moves = list(pokemon_data.get("refused_moves", []))
            self.forgotten_moves = list(pokemon_data.get("forgotten_moves", []))
            
            # Précharger l'image et les capacités en parallèle
            def load_player_image():
                if self.player_pokemon:
                    self.player_pokemon._load_image()
            
            def load_player_moves():
                if self.player_pokemon:
                    saved_moves = pokemon_data.get("moves") if pokemon_data else None
                    self.player_moves = self.load_pokemon_moves(self.player_pokemon, saved_moves=saved_moves)
            
            def load_wild_moves():
                self.wild_moves = self.load_pokemon_moves(wild_pokemon)
            
            # Lancer les chargements en parallèle
            threads = [
                threading.Thread(target=load_player_image),
                threading.Thread(target=load_player_moves),
                threading.Thread(target=load_wild_moves)
            ]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
        else:
            # Pas de pokémon: charger juste les capacités du pokémon sauvage
            def load_wild_moves():
                self.wild_moves = self.load_pokemon_moves(wild_pokemon)
            
            thread = threading.Thread(target=load_wild_moves)
            thread.start()
            thread.join()
        
        self.current_menu = "main"
        self.selected_action = 0
        self.selected_move = 0
        self.battle_log = []
        
        # Réinitialiser les modificateurs de stats
        self.player_stat_mods = {"attack": 0, "defense": 0, "speed": 0}
        self.wild_stat_mods = {"attack": 0, "defense": 0, "speed": 0}
        
        # Réinitialiser le délai d'attaque de l'adversaire
        self.enemy_attack_delay = 0
        self.enemy_attack_pending = False
        
        # Réinitialiser l'animation de capture pour éviter qu'elle persiste entre combats
        self.capture_animation.reset()

        # Réinitialiser le menu de relâchement
        self.captured_pending = None
        self.release_index = 0
        
        self.add_to_log(f"Un {wild_pokemon.name} sauvage apparaît !")
        if self.player_pokemon:
            self.add_to_log(f"Allez, {self.player_pokemon.name} !")
        else:
            self.add_to_log("Aucun Pokémon disponible !")

        # Échange en deux étapes dans le menu switch (None = pas de sélection en attente)
        self.switch_pending = None


    
    def load_pokemon_moves(self, pokemon, saved_moves=None):
        """Charge les capacités du Pokémon (priorité aux moves sauvegardées)."""
        # Si des capacités sont sauvegardées sur l'équipe, les utiliser
        if saved_moves:
            moves_with_pp = []
            for move in saved_moves:
                move_level = move.get("level", 0)
                max_pp = calculate_move_pp(move_level)
                power = calculate_move_power(move_level)
                saved_max_pp = move.get("max_pp", max_pp)
                saved_pp = move.get("pp", saved_max_pp)
                moves_with_pp.append({
                    "name": move.get("name"),
                    "name_fr": move.get("name_fr", move.get("name", "")),
                    "type": move.get("type", "Normal"),
                    "damage_class": move.get("damage_class", "physical"),
                    "stat_changes": move.get("stat_changes", []),
                    "heal_percent": move.get("heal_percent", 0),
                    "level": move_level,
                    "power": move.get("power", power),
                    "pp": min(saved_pp, saved_max_pp),
                    "max_pp": saved_max_pp
                })
            return moves_with_pp

        # Sinon, charger les capacités par niveau
        all_moves = get_pokemon_moves_by_level(pokemon.name, pokemon.level)
        # Prendre les 4 dernières capacités apprises (les plus récentes)
        base_moves = all_moves[-4:] if len(all_moves) >= 4 else all_moves
        
        # Ajouter les PP et la puissance à chaque capacité
        moves_with_pp = []
        for move in base_moves:
            max_pp = calculate_move_pp(move["level"])
            power = calculate_move_power(move["level"])
            moves_with_pp.append({
                "name": move["name"],
                "name_fr": move["name_fr"],
                "type": move["type"],
                "damage_class": move["damage_class"],
                "stat_changes": move["stat_changes"],
                "heal_percent": move["heal_percent"],
                "level": move["level"],
                "power": power,
                "pp": max_pp,
                "max_pp": max_pp
            })
        return moves_with_pp

    def add_to_log(self, message):
        """Ajoute un message au journal de combat."""
        self.battle_log.append(message)
        if len(self.battle_log) > self.max_log_lines:
            self.battle_log.pop(0)

    def move_selection_up(self):
        """Déplace la sélection vers le haut."""
        if self.current_menu == "main":
            if self.selected_action > 1:
                self.selected_action -= 2
        elif self.current_menu == "moves":
            if self.selected_move > 1:
                self.selected_move -= 2
        elif self.current_menu == "switch":
            if self.player and self.player.equipe:
                new_index = self.switch_index - 1
                require_ko = self.pending_item_target_requires_ko
                while new_index >= 0:
                    hp_value = int(self.player_current_hp) if new_index == 0 else self.player.equipe[new_index].get("current_hp", self.player.equipe[new_index].get("hp", 0))
                    if (require_ko and hp_value <= 0) or (not require_ko and hp_value > 0):
                        self.switch_index = new_index
                        break
                    new_index -= 1
        elif self.current_menu == "inventory":
            if self.inventory_items:
                self.inventory_index = max(0, self.inventory_index - 1)
        elif self.current_menu == "release":
            if self.player and self.player.equipe:
                self.release_index = max(0, self.release_index - 1)

    def move_selection_down(self):
        """Déplace la sélection vers le bas."""
        if self.current_menu == "main":
            if self.selected_action < 2:
                self.selected_action += 2
        elif self.current_menu == "moves":
            if self.selected_move < min(len(self.player_moves) - 1, 2):
                self.selected_move += 2
        elif self.current_menu == "switch":
            if self.player and self.player.equipe:
                new_index = self.switch_index + 1
                require_ko = self.pending_item_target_requires_ko
                max_index = len(self.player.equipe) - 1
                while new_index <= max_index:
                    hp_value = int(self.player_current_hp) if new_index == 0 else self.player.equipe[new_index].get("current_hp", self.player.equipe[new_index].get("hp", 0))
                    if (require_ko and hp_value <= 0) or (not require_ko and hp_value > 0):
                        self.switch_index = new_index
                        break
                    new_index += 1
        elif self.current_menu == "inventory":
            if self.inventory_items:
                self.inventory_index = min(len(self.inventory_items) - 1, self.inventory_index + 1)
        elif self.current_menu == "release":
            if self.player and self.player.equipe:
                self.release_index = min(len(self.player.equipe) - 1, self.release_index + 1)

    def move_selection_left(self):
        """Déplace la sélection vers la gauche."""
        if self.current_menu == "main":
            if self.selected_action % 2 == 1:
                self.selected_action -= 1
        elif self.current_menu == "moves":
            if self.selected_move % 2 == 1:
                self.selected_move -= 1
        elif self.current_menu == "switch":
            return
        elif self.current_menu == "inventory":
            return

    def move_selection_right(self):
        """Déplace la sélection vers la droite."""
        if self.current_menu == "main":
            if self.selected_action % 2 == 0 and self.selected_action < 3:
                self.selected_action += 1
        elif self.current_menu == "moves":
            if self.selected_move % 2 == 0 and self.selected_move < len(self.player_moves) - 1:
                self.selected_move += 1
        elif self.current_menu == "switch":
            return
        elif self.current_menu == "inventory":
            return

    def get_selected_action(self):
        """Retourne l'action actuellement sélectionnée."""
        return self.actions[self.selected_action]

    def get_selected_move(self):
        """Retourne la capacité actuellement sélectionnée."""
        if self.selected_move < len(self.player_moves):
            return self.player_moves[self.selected_move]
        return None

    def show_moves_menu(self):
        """Affiche le menu des capacités."""
        self.current_menu = "moves"
        self.selected_move = 0

    def show_switch_menu(self):
        """Affiche le menu de changement de Pokémon pendant le combat."""
        self.current_menu = "switch"
        self.switch_index = 0
        if self.player and self.player.equipe:
            require_ko = self.pending_item_target_requires_ko
            for i, p in enumerate(self.player.equipe):
                hp_value = int(self.player_current_hp) if i == 0 else p.get("current_hp", p.get("hp", 0))
                if (require_ko and hp_value <= 0) or (not require_ko and hp_value > 0):
                    self.switch_index = i
                    break

    def show_inventory_menu(self):
        """Affiche le menu d'inventaire (sac) en combat."""
        self.current_menu = "inventory"
        self.inventory_items = []
        self.inventory_index = 0
        if not self.player:
            return
        # Convertir dict en liste de tuples (name, count)
        allowed_items = {
            "Pokéball",
            "PokeBall",
            "Poke ball",
            "Superball",
            "Hyperball",
            "Masterball",
            "Potion",
            "Potion Super",
            "Potion Max",
            "Rappel",
        }
        for name, count in self.player.inventory.items():
            if name not in allowed_items:
                continue
            self.inventory_items.append({"name": name, "count": count})

    def show_release_menu(self, captured_pokemon):
        """Affiche le menu pour relâcher un Pokémon (équipe pleine)."""
        self.current_menu = "release"
        self.release_index = 0
        self.captured_pending = captured_pokemon

    def show_main_menu(self):
        """Retourne au menu principal."""
        self.current_menu = "main"

    def start_capture_animation(self, vibrations=1, ball_type="Pokéball"):
        """Lance l'animation de pokéball."""
        self.capture_animation.start(vibrations, ball_type=ball_type)
    
    def update_capture_animation(self):
        """Met à jour l'animation de pokéball (appelée chaque frame)."""
        self.capture_animation.update()
    
    # Propriétés pour la compatibilité avec le code existant dans main.py
    @property
    def capture_animation_active(self):
        """Accède à capture_animation.animation_active pour compatibilité."""
        return self.capture_animation.animation_active
    
    @property
    def capture_animation_time(self):
        """Accède à capture_animation.animation_time pour compatibilité."""
        return self.capture_animation.animation_time
    
    @capture_animation_time.setter
    def capture_animation_time(self, value):
        """Définit capture_animation.animation_time pour compatibilité."""
        self.capture_animation.animation_time = value
    
    @property
    def capture_success(self):
        """Accède à capture_animation.success pour compatibilité."""
        return self.capture_animation.success
    
    @capture_success.setter
    def capture_success(self, value):
        """Définit capture_animation.success pour compatibilité."""
        self.capture_animation.success = value
    
    @property
    def captured_pokemon(self):
        """Accède à capture_animation.captured_pokemon pour compatibilité."""
        return self.capture_animation.captured_pokemon
    
    @captured_pokemon.setter
    def captured_pokemon(self, value):
        """Définit capture_animation.captured_pokemon pour compatibilité."""
        self.capture_animation.captured_pokemon = value
    
    def show_victory_messages(self, messages):
        """Ajoute les messages de victoire au log et attend confirmation."""
        for msg in messages:
            self.add_to_log(msg)
        self.add_to_log("--- Appuyez sur Entrée ---")
        self.waiting_for_input = True
    
    def next_victory_message(self):
        """Termine l'affichage des messages."""
        self.waiting_for_input = False
        return True  # Retour au menu

    def check_new_moves(self, pokemon):
        """Vérifie si le Pokémon peut apprendre une nouvelle capacité et retourne les infos.
        Une capacité n'est proposée que si elle est exactement au niveau du pokémon ET n'a pas été refusée."""
        # Récupérer toutes les capacités disponibles au niveau actuel
        all_moves = get_pokemon_moves_by_level(pokemon.name, pokemon.level)
        
        # Récupérer les capacités actuelles du Pokémon
        current_move_names = [move["name"] for move in self.player_moves]
        
        # Trouver les capacités exactement au niveau du pokémon, non encore apprises ET non refusées/oubliées
        new_moves = [
            move for move in all_moves
            if move["level"] == pokemon.level  # Vérifier que la capacité est exactement au bon niveau
            and move["name"] not in current_move_names
            and move["name"] not in self.refused_moves
            and move["name"] not in self.forgotten_moves
        ]
        
        # Retourner la dernière capacité apprendre (la plus puissante/récente au même niveau)
        if new_moves:
            return sorted(new_moves, key=lambda m: m["level"])[-1]
        return None

    def replace_move(self, slot_index, new_move):
        """Remplace une capacité du Pokémon par une nouvelle."""
        if 0 <= slot_index < len(self.player_moves):
            old_move_name = self.player_moves[slot_index]["name_fr"]
            old_move_key = self.player_moves[slot_index]["name"]
            max_pp = calculate_move_pp(new_move["level"])
            power = calculate_move_power(new_move["level"])
            
            self.player_moves[slot_index] = {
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
            }
            if old_move_key not in self.forgotten_moves:
                self.forgotten_moves.append(old_move_key)
            self.add_to_log(f"{old_move_name} a été remplacée!")

    def use_move(self, attacker, defender, move, attacker_is_player=True):
        """Utilise une capacité (attaque, buff, debuff ou soin)."""
        # Lancer l'animation d'attaque
        self.attack_animation.start(is_player_attack=attacker_is_player)
        
        # Si c'est l'attaque du joueur, programmer l'attaque de l'adversaire avec délai
        if attacker_is_player:
            self.enemy_attack_pending = True
            self.enemy_attack_delay = 60  # Délai de 60 frames (~1 seconde à 60 FPS)
        
        move_name = move.get("name_fr", move["name"].replace("-", " ").title())
        
        # Vérifier les PP
        if move["pp"] <= 0:
            if attacker_is_player:
                self.add_to_log(f"{move_name} n'a plus de PP !")
            return 0
        
        # Consommer un PP
        move["pp"] -= 1
        
        damage_class = move.get("damage_class", "physical")
        
        # Attaque de statut (buff/debuff/heal)
        if damage_class == "status":
            self.add_to_log(f"{attacker.name} utilise {move_name} !")
            
            # Définir la fonction de soin
            def heal_callback(heal_percent):
                heal_amount = int(attacker.hp * heal_percent / 100)
                if attacker_is_player:
                    old_hp = self.player_current_hp
                    self.player_current_hp = min(self.player_current_hp + heal_amount, attacker.hp)
                    return self.player_current_hp - old_hp
                else:
                    old_hp = self.wild_current_hp
                    self.wild_current_hp = min(self.wild_current_hp + heal_amount, attacker.hp)
                    return self.wild_current_hp - old_hp
            
            # Appliquer les effets de statut via battle_logic
            messages = apply_status_move(
                move,
                self.player_stat_mods if attacker_is_player else self.wild_stat_mods,
                self.wild_stat_mods if attacker_is_player else self.player_stat_mods,
                heal_callback
            )
            
            for msg in messages:
                self.add_to_log(msg)
            
            return 0
        
        # Attaque offensive - utiliser battle_logic
        damage, critical, effectiveness_msg = calculate_damage(
            attacker, defender, move,
            self.player_stat_mods if attacker_is_player else self.wild_stat_mods,
            self.wild_stat_mods if attacker_is_player else self.player_stat_mods
        )
        
        # Appliquer les dégâts
        if attacker_is_player:
            self.wild_current_hp = max(0, self.wild_current_hp - damage)
        else:
            self.player_current_hp = max(0, self.player_current_hp - damage)
        
        # Messages de log
        self.add_to_log(f"{attacker.name} utilise {move_name} !")
        if critical:
            self.add_to_log(f"Coup critique ! {damage} dégâts")
        elif effectiveness_msg:
            self.add_to_log(effectiveness_msg)
        else:
            self.add_to_log(f"{defender.name} perd {damage} HP")
        
        return damage

    def wild_pokemon_turn(self):
        """Tour du Pokémon sauvage."""
        if not self.wild_moves:
            self.add_to_log(f"{self.wild_pokemon.name} ne peut pas attaquer !")
            return
        
        # Choisir une capacité via battle_logic
        chosen_move = choose_wild_move(self.wild_moves)
        
        if not chosen_move:
            self.add_to_log(f"{self.wild_pokemon.name} n'a plus de PP !")
            return
        
        self.use_move(self.wild_pokemon, self.player_pokemon, chosen_move, attacker_is_player=False)

    def draw_pokemon_with_rotation(self, pokemon, position, max_size=(96, 96), rotation=0, flip=False, is_wild=False):
        """Dessine un pokémon avec rotation pour l'animation d'attaque."""
        if rotation == 0:
            # Pas de rotation, dessin normal
            pokemon.draw(self._display_surf, position, max_size=max_size, flip=flip)
        else:
            # Dessiner avec rotation
            # Créer une surface temporaire avec le pokémon
            temp_surface = pygame.Surface((max_size[0] * 1.5, max_size[1] * 1.5), pygame.SRCALPHA)
            
            # Dessiner le pokémon sur la surface temporaire (centré)
            offset_x = int(max_size[0] * 0.25)
            offset_y = int(max_size[1] * 0.25)
            pokemon.draw(temp_surface, (offset_x, offset_y), max_size=max_size, flip=flip)
            
            # Appliquer la rotation autour du centre
            center_x = int(max_size[0] * 0.75)
            center_y = int(max_size[1] * 0.75)
            rotated = pygame.transform.rotate(temp_surface, rotation)
            rotated_rect = rotated.get_rect(center=(center_x, center_y))
            
            # Blitter la surface rotatée
            blit_x = position[0] - rotated_rect.width // 2 + max_size[0] // 2
            blit_y = position[1] - rotated_rect.height // 2 + max_size[1] // 2
            self._display_surf.blit(rotated, (blit_x, blit_y))

    def draw(self):
        # Fond de combat
        background_color = (200, 220, 240)
        self._display_surf.fill(background_color)
        
        if not self.wild_pokemon or not self.player_pokemon:
            error_text = TextBox((0, 0, self.width, self.height), text="Combat non initialisé", text_color=(255, 0, 0), font_size=32)
            error_text.drawCenter(self._display_surf, self.height // 2)
            return
        
        # Zone supérieure - Pokémon ennemi
        enemy_zone = pygame.Rect(0, 0, self.width, 200)
        pygame.draw.rect(self._display_surf, (180, 210, 230), enemy_zone)
        
        # Afficher le Pokémon ennemi (ou animation pokéball)
        if self.capture_animation.animation_active:
            # Afficher l'animation vibrante de pokéball (plus bas et plus à droite)
            self.capture_animation.draw(self._display_surf, self.width - 170, 60)
        elif self.capture_animation.pokeball_persist:
            # Après capture réussie, conserver la pokéball sur le terrain
            self.capture_animation.draw(self._display_surf, self.width - 170, 60)
        else:
            # Afficher le pokémon ennemi avec animation d'attaque si active
            enemy_x = self.width - 200 + self.attack_animation.get_offset()
            self.draw_pokemon_with_rotation(self.wild_pokemon, (enemy_x, 30), max_size=(150, 150), 
                                           rotation=self.attack_animation.get_rotation(), is_wild=True)
        
        # Barre d'info du Pokémon ennemi
        enemy_info_rect = pygame.Rect(20, 20, 200, 80)
        pygame.draw.rect(self._display_surf, (255, 255, 255), enemy_info_rect, border_radius=10)
        pygame.draw.rect(self._display_surf, (0, 0, 0), enemy_info_rect, width=2, border_radius=10)
        
        enemy_name = TextBox((25, 25, 190, 25), text=f"{self.wild_pokemon.name}", text_color=(0, 0, 0), font_size=24)
        enemy_name.drawPos(self._display_surf, 30, 32)
        
        enemy_level = TextBox((25, 45, 190, 20), text=f"Niv. {self.wild_pokemon.level}", text_color=(80, 80, 80), font_size=18)
        enemy_level.drawPos(self._display_surf, 30, 58)
        
        # Barre de HP du Pokémon ennemi
        hp_bar_width = 180
        enemy_hp_percentage = max(0, self.wild_current_hp / self.wild_pokemon.hp)
        enemy_hp_color = (0, 255, 0) if enemy_hp_percentage > 0.5 else (255, 165, 0) if enemy_hp_percentage > 0.2 else (255, 0, 0)
        
        pygame.draw.rect(self._display_surf, (100, 100, 100), (30, 75, hp_bar_width, 10), border_radius=5)
        pygame.draw.rect(self._display_surf, enemy_hp_color, (30, 75, int(hp_bar_width * enemy_hp_percentage), 10), border_radius=5)
        
        # Zone inférieure - Pokémon du joueur
        player_zone = pygame.Rect(0, 200, self.width, 150)
        pygame.draw.rect(self._display_surf, (170, 200, 220), player_zone)
        
        # Afficher le Pokémon du joueur (retourné vers l'adversaire) avec animation d'attaque si active
        player_x = 50 + self.attack_animation.get_offset()
        self.draw_pokemon_with_rotation(self.player_pokemon, (player_x, 200), max_size=(140, 140), 
                                       rotation=self.attack_animation.get_rotation(), flip=True, is_wild=False)
        
        # Barre d'info du Pokémon du joueur
        player_info_rect = pygame.Rect(self.width - 220, 220, 200, 100)
        pygame.draw.rect(self._display_surf, (255, 255, 255), player_info_rect, border_radius=10)
        pygame.draw.rect(self._display_surf, (0, 0, 0), player_info_rect, width=2, border_radius=10)
        
        player_name = TextBox((0, 0, 190, 25), text=f"{self.player_pokemon.name}", text_color=(0, 0, 0), font_size=24)
        player_name.drawPos(self._display_surf, self.width - 210, 235)

        player_level = TextBox((0, 0, 190, 20), text=f"Niv. {self.player_pokemon.level}", text_color=(80, 80, 80), font_size=18)
        player_level.drawPos(self._display_surf, self.width - 210, 262)
        
        # Barre de HP du Pokémon du joueur avec valeurs
        player_hp_percentage = max(0, self.player_current_hp / self.player_pokemon.hp)
        player_hp_color = (0, 255, 0) if player_hp_percentage > 0.5 else (255, 165, 0) if player_hp_percentage > 0.2 else (255, 0, 0)
        
        hp_label = f"HP: {int(self.player_current_hp)}/{self.player_pokemon.hp}"
        hp_text = TextBox((0, 0, 190, 18), text=hp_label, text_color=(0, 0, 0), font_size=16)
        # Aligné sur la ligne du niveau et plaqué à droite dans la bulle
        hp_text_width = hp_text.font.size(hp_label)[0]
        hp_text.drawPos(self._display_surf, self.width - 30 - hp_text_width, 262)
        
        pygame.draw.rect(self._display_surf, (100, 100, 100), (self.width - 210, 285, hp_bar_width, 12), border_radius=5)
        pygame.draw.rect(self._display_surf, player_hp_color, (self.width - 210, 285, int(hp_bar_width * player_hp_percentage), 12), border_radius=5)

        # Barre d'expérience du joueur (remontée pour éviter le bas de la carte)
        exp_ratio = self.player_pokemon.exp / max(1, self.player_pokemon.exp_to_next)
        exp_bar_width = hp_bar_width
        exp_bar_x = self.width - 210
        exp_bar_y = 302
        exp_bar_h = 8
        pygame.draw.rect(self._display_surf, (80, 80, 160), (exp_bar_x, exp_bar_y, exp_bar_width, exp_bar_h), border_radius=4)
        pygame.draw.rect(self._display_surf, (140, 180, 255), (exp_bar_x, exp_bar_y, int(exp_bar_width * exp_ratio), exp_bar_h), border_radius=4)
        exp_label = f"EXP: {int(self.player_pokemon.exp)}/{self.player_pokemon.exp_to_next}"
        exp_text = TextBox((0, 0, 190, 14), text=exp_label, text_color=(255, 255, 255), font_size=12)
        exp_text_width = exp_text.font.size(exp_label)[0]
        exp_text_height = exp_text.font.size(exp_label)[1]
        exp_text_x = exp_bar_x + exp_bar_width // 2 - exp_text_width // 2
        exp_text_y = exp_bar_y + (exp_bar_h - exp_text_height) // 2
        exp_text.drawPos(self._display_surf, exp_text_x, exp_text_y)
        
        # Zone d'actions et journal
        action_zone = pygame.Rect(0, 350, self.width, 130)
        pygame.draw.rect(self._display_surf, (230, 240, 250), action_zone)
        
        # Journal de combat
        log_rect = pygame.Rect(20, 360, self.width - 260, 120)
        pygame.draw.rect(self._display_surf, (255, 255, 255), log_rect, border_radius=8)
        pygame.draw.rect(self._display_surf, (0, 0, 0), log_rect, width=2, border_radius=8)
        
        y_offset = 370
        for log_line in self.battle_log[-self.max_log_lines:]:
            log_text = TextBox((0, 0, self.width - 280, 22), text=log_line, text_color=(0, 0, 0), font_size=20)
            log_text.drawPos(self._display_surf, 30, y_offset)
            y_offset += 28
        
        # Afficher le menu approprié
        if self.current_menu == "main":
            self.draw_main_menu()
        elif self.current_menu == "moves":
            self.draw_moves_menu()
        elif self.current_menu == "switch":
            self.draw_switch_menu()
        elif self.current_menu == "inventory":
            self.draw_inventory_menu()
        elif self.current_menu == "release":
            self.draw_release_menu()

    def draw_main_menu(self):
        """Dessine le menu principal d'actions."""
        action_start_x = self.width - 220
        action_start_y = 360
        button_width = 100
        button_height = 40
        spacing = 10
        
        for i, action in enumerate(self.actions):
            row = i // 2
            col = i % 2
            x = action_start_x + col * (button_width + spacing)
            y = action_start_y + row * (button_height + spacing)
            
            # Couleur différente pour l'action sélectionnée
            if i == self.selected_action:
                bg_color = (100, 150, 255)
                text_color = (255, 255, 255)
            else:
                bg_color = (200, 220, 255)
                text_color = (0, 0, 0)
            
            # Dessiner le bouton
            button_rect = pygame.Rect(x, y, button_width, button_height)
            pygame.draw.rect(self._display_surf, bg_color, button_rect, border_radius=8)
            pygame.draw.rect(self._display_surf, (0, 0, 0), button_rect, width=2, border_radius=8)
            
            # Texte du bouton centré
            text_surf = pygame.font.Font(None, 22).render(action, True, text_color)
            text_x = x + button_width // 2 - text_surf.get_width() // 2
            text_y = y + button_height // 2 - text_surf.get_height() // 2
            self._display_surf.blit(text_surf, (text_x, text_y))

    def draw_moves_menu(self):
        """Dessine le menu des capacités."""
        action_start_x = self.width - 220
        action_start_y = 360
        button_width = 100
        button_height = 40
        spacing = 10
        
        type_colors = {
            "Feu": (255, 120, 80), "Eau": (80, 140, 255), "Plante": (120, 200, 120),
            "Electrik": (255, 220, 80), "Glace": (150, 200, 255), "Combat": (200, 60, 60),
            "Psy": (255, 120, 200), "Insecte": (170, 200, 80), "Roche": (200, 170, 120),
            "Sol": (210, 180, 110), "Spectre": (140, 120, 180), "Acier": (180, 180, 200),
            "Dragon": (100, 150, 255), "Ténèbres": (110, 110, 140), "Fée": (255, 170, 220),
            "Vol": (140, 200, 255), "Poison": (170, 110, 200), "Normal": (220, 220, 220)
        }

        for i, move in enumerate(self.player_moves):
            row = i // 2
            col = i % 2
            x = action_start_x + col * (button_width + spacing)
            y = action_start_y + row * (button_height + spacing)
            
            # Couleur selon le type
            base_color = type_colors.get(move.get("type", "Normal"), (220, 220, 220))
            if i == self.selected_move:
                # Surbrillance plus lisible : couleur plus vive + contour épais
                bg_color = tuple(min(255, int(c * 0.65) + 80) for c in base_color)
                text_color = (0, 0, 0)
            else:
                bg_color = base_color
                text_color = (0, 0, 0)
            
            # Vérifier si la capacité est utilisable
            is_usable = move["pp"] > 0
            if not is_usable:
                bg_color = (150, 150, 150)  # Grisé si PP=0
                text_color = (100, 100, 100)
            
            # Dessiner le bouton
            button_rect = pygame.Rect(x, y, button_width, button_height)
            pygame.draw.rect(self._display_surf, bg_color, button_rect, border_radius=8)
            border_width = 3 if i == self.selected_move else 2
            pygame.draw.rect(self._display_surf, (0, 0, 0), button_rect, width=border_width, border_radius=8)
            
            # Nom de la capacité en français (raccourci si trop long)
            move_name = move.get("name_fr", move["name"].replace("-", " ").title())
            if len(move_name) > 12:
                move_name = move_name[:10] + ".."
            
            # Texte du bouton centré
            text_surf = pygame.font.Font(None, 18).render(move_name, True, text_color)
            text_x = x + button_width // 2 - text_surf.get_width() // 2
            text_y = y + button_height // 2 - text_surf.get_height() // 2 - 8
            self._display_surf.blit(text_surf, (text_x, text_y))
            
            # Afficher les PP restants
            pp_text = f"PP: {move['pp']}/{move['max_pp']}"
            pp_color = text_color if is_usable else (80, 80, 80)
            level_surf = pygame.font.Font(None, 14).render(pp_text, True, pp_color)
            level_x = x + button_width // 2 - level_surf.get_width() // 2
            level_y = y + button_height // 2 + 5
            self._display_surf.blit(level_surf, (level_x, level_y))
        
        # Texte "Retour" en bas
        retour_text = TextBox((0, 0, 200, 20), text="Échap: Retour", text_color=(80, 80, 80), font_size=16)
        retour_text.drawPos(self._display_surf, action_start_x, action_start_y + 95)

    def draw_switch_menu(self):
        """Dessine le menu de sélection d'un Pokémon de l'équipe en combat (liste verticale simple)."""
        panel_x = 40
        panel_w = 420
        item_h = 26
        padding = 10
        count = len(self.player.equipe) if self.player and self.player.equipe else 0
        panel_h = padding * 2 + max(1, count) * (item_h + 6)
        # Limiter la hauteur si trop grande
        max_h = 220
        if panel_h > max_h:
            panel_h = max_h
        # Positionner le panneau pour qu'il tienne à l'écran
        panel_y = max(20, (self.height - panel_h) // 2)

        pygame.draw.rect(self._display_surf, (255, 255, 255), (panel_x, panel_y, panel_w, panel_h), border_radius=8)
        pygame.draw.rect(self._display_surf, (0, 0, 0), (panel_x, panel_y, panel_w, panel_h), width=2, border_radius=8)

        if not self.player or not self.player.equipe:
            TextBox((0, 0, 200, 20), text="Aucun Pokémon", text_color=(80, 80, 80), font_size=18).drawPos(self._display_surf, panel_x + 20, panel_y + 10)
            return

        # Afficher la liste verticalement pour plus de lisibilité
        y = panel_y + padding
        for i, p in enumerate(self.player.equipe):
            is_selected = i == self.switch_index
            is_pending = (hasattr(self, 'switch_pending') and self.switch_pending is not None and i == self.switch_pending)
            is_fainted = (self.fainted_index is not None and i == self.fainted_index)
            name = p.get("name", "?")
            level = p.get("level", 1)
            hp_max = p.get("hp", 0)
            if i == 0:
                hp_current = int(self.player_current_hp)
            else:
                hp_current = p.get("current_hp", p.get("hp", 0))

            is_ko = hp_current <= 0

            # Afficher surbrillance différente si en attente de swap
            if is_ko or is_fainted:
                bg = (200, 80, 80)
                color = (255, 255, 255)
            elif is_selected:
                bg = (120, 180, 255)
                color = (255, 255, 255)
            elif is_pending:
                bg = (100, 200, 120)
                color = (0, 0, 0)
            else:
                bg = (240, 240, 240)
                color = (0, 0, 0)

            item_rect = pygame.Rect(panel_x + 8, y, panel_w - 16, item_h)
            pygame.draw.rect(self._display_surf, bg, item_rect, border_radius=6)
            pygame.draw.rect(self._display_surf, (0, 0, 0), item_rect, width=1, border_radius=6)

            label = f"{name}  (Niv. {level})  HP: {hp_current}/{hp_max}"
            TextBox((0, 0, panel_w - 32, item_h), text=label, text_color=color, font_size=16).drawPos(self._display_surf, panel_x + 14, y + 4)

            y += item_h + 6

        TextBox((0, 0, 320, 18), text="Haut/Bas: Sélection | Entrée: Marquer -> Entrée: Échanger | Échap: Annuler", text_color=(80, 80, 80), font_size=14).drawPos(self._display_surf, panel_x + 10, panel_y + panel_h + 6)

    def draw_inventory_menu(self):
        """Dessine le menu d'inventaire en combat (taille dynamique)."""
        panel_x = 40
        panel_w = 420
        item_h = 26
        padding = 16
        
        # Calculer la hauteur dynamique selon le nombre d'items (qui est déjà construit dans show_inventory_menu)
        if not self.inventory_items:
            panel_h = 60  # Hauteur minimale pour "Sac vide"
        else:
            # Hauteur = padding + (nombre d'items * hauteur d'item) + espaces + texte instructions
            num_items = len(self.inventory_items)
            panel_h = padding * 2 + num_items * (item_h + 6) + 20
        
        # Limiter la hauteur maximale pour ne pas déborder
        max_h = 140
        panel_h = min(panel_h, max_h)
        
        # Positionner le panneau
        panel_y = 360
        
        pygame.draw.rect(self._display_surf, (255, 255, 255), (panel_x, panel_y, panel_w, panel_h), border_radius=8)
        pygame.draw.rect(self._display_surf, (0, 0, 0), (panel_x, panel_y, panel_w, panel_h), width=2, border_radius=8)

        if not self.inventory_items:
            TextBox((0, 0, 200, 20), text="Sac vide", text_color=(80, 80, 80), font_size=18).drawPos(self._display_surf, panel_x + 20, panel_y + 10)
            return

        # Liste verticale claire
        y = panel_y + 8
        for i, it in enumerate(self.inventory_items):
            is_selected = i == self.inventory_index
            name = it.get("name")
            count = it.get("count")
            bg = (240, 240, 240) if not is_selected else (120, 180, 255)
            item_rect = pygame.Rect(panel_x + 8, y, panel_w - 16, item_h)
            pygame.draw.rect(self._display_surf, bg, item_rect, border_radius=6)
            pygame.draw.rect(self._display_surf, (0, 0, 0), item_rect, width=1, border_radius=6)

            q_text = "∞" if count is None else str(count)
            label = f"{name}  x{q_text}"
            color = (0, 0, 0) if not is_selected else (255, 255, 255)
            TextBox((0, 0, panel_w - 32, item_h), text=label, text_color=color, font_size=16).drawPos(self._display_surf, panel_x + 14, y + 2)

            y += item_h + 6

        TextBox((0, 0, 300, 18), text="Haut/Bas: Sélection | Entrée: Utiliser | Échap: Annuler", text_color=(80, 80, 80), font_size=14).drawPos(self._display_surf, panel_x + 10, panel_y + panel_h + 6)

    def draw_release_menu(self):
        """Dessine le menu de relâchement d'un Pokémon (équipe pleine) - centré sur l'écran."""
        # Calcul des dimensions
        panel_w = 500
        item_h = 28
        padding = 15
        count = len(self.player.equipe) if self.player and self.player.equipe else 0
        
        # Hauteur du panel avec les items et un peu d'espace pour tous les 6 pokémons
        content_h = padding + 30 + count * (item_h + 6) + 50  # Espace pour titre + items + textes bas
        max_h = 420  # Augmenté pour accommoder 6 pokémons
        if content_h > max_h:
            content_h = max_h
        
        # Centrer horizontalement et verticalement sur l'écran
        panel_x = (self.width - panel_w) // 2
        panel_y = (self.height - content_h) // 2
        
        # Fond semi-transparent en arrière-plan pour mieux faire ressortir le menu
        overlay = pygame.Surface((self.width, self.height))
        overlay.set_alpha(80)
        overlay.fill((0, 0, 0))
        self._display_surf.blit(overlay, (0, 0))
        
        # Dessiner le panel principal
        pygame.draw.rect(self._display_surf, (255, 255, 255), (panel_x, panel_y, panel_w, content_h), border_radius=12)
        pygame.draw.rect(self._display_surf, (50, 50, 50), (panel_x, panel_y, panel_w, content_h), width=3, border_radius=12)

        if not self.player or not self.player.equipe:
            TextBox((0, 0, 200, 20), text="Aucun Pokémon", text_color=(80, 80, 80), font_size=18).drawPos(self._display_surf, panel_x + 20, panel_y + padding)
            return

        # Titre du menu
        title_text = "RELÂCHER UN POKÉMON"
        TextBox((0, 0, panel_w - 20, 24), text=title_text, text_color=(50, 50, 50), font_size=18).drawPos(self._display_surf, panel_x + 10, panel_y + 8)
        
        # Liste des pokémons
        y = panel_y + padding + 32
        
        for i, p in enumerate(self.player.equipe):
            is_selected = i == self.release_index
            name = p.get("name", "?")
            level = p.get("level", 1)
            hp_max = p.get("hp", 0)
            hp_current = p.get("current_hp", hp_max)

            if is_selected:
                bg = (220, 100, 100)
                color = (255, 255, 255)
                indicator = "→ "
            else:
                bg = (245, 245, 245)
                color = (0, 0, 0)
                indicator = "  "

            item_rect = pygame.Rect(panel_x + 12, y, panel_w - 24, item_h)
            pygame.draw.rect(self._display_surf, bg, item_rect, border_radius=6)
            pygame.draw.rect(self._display_surf, (100, 100, 100), item_rect, width=1, border_radius=6)

            label = f"{indicator}{name}  Niv. {level}  HP: {hp_current}/{hp_max}"
            TextBox((0, 0, panel_w - 40, item_h), text=label, text_color=color, font_size=15).drawPos(self._display_surf, panel_x + 20, y + 5)
            y += item_h + 6

        # Message d'information
        capture_name = self.captured_pending.get("name") if self.captured_pending else "?"
        info_text = f"Remplacer par {capture_name} ?"
        TextBox((0, 0, panel_w - 20, 18), text=info_text, text_color=(60, 60, 60), font_size=13).drawPos(self._display_surf, panel_x + 10, panel_y + content_h - 42)
        
        # Instructions
        TextBox((0, 0, panel_w - 20, 16), text="↑↓: Sélectionner | ENTRÉE: Relâcher | ÉCHAP: Annuler", text_color=(80, 80, 80), font_size=12).drawPos(self._display_surf, panel_x + 10, panel_y + content_h - 20)

class ShopScreen(Screen):
    """Écran de la boutique où acheter des items."""
    # Prix des items à la boutique - organisés par colonne (potions à gauche, pokéballs à droite)
    SHOP_ITEMS = {
        "Potion": {"price": 300, "description": "Restaure 20 PV"},
        "Pokéball": {"price": 200, "description": "Pour attraper des Pokémon"},
        "Potion Super": {"price": 700, "description": "Restaure 50 PV"},
        "Superball": {"price": 600, "description": "Meilleur taux de capture"},
        "Potion Max": {"price": 2500, "description": "Restaure tous les PV"},
        "Hyperball": {"price": 1000, "description": "Très bon taux de capture"},
        "Rappel": {"price": 1200, "description": "Rend 50% des PV"},
        "Multi-Exp": {"price": 1500, "description": "Double XP permanent"},
        "Masterball": {"price": 10000, "description": "Capture garantie !"},
        "CT Random": {"price": 800, "description": "Attaque aléatoire à apprendre"},
    }
    
    def __init__(self, display_surf, width=640, height=480, player=None):
        super().__init__(display_surf, width, height)
        self.player = player
        self.selected_item = 0
        self.shop_items_list = list(self.SHOP_ITEMS.keys())
    
    def move_selection_left(self):
        """Sélectionner l'item à gauche (colonne précédente)."""
        # Si on est dans la colonne de droite (colonne 1), aller à gauche (colonne 0)
        if self.selected_item % 2 == 1:
            self.selected_item -= 1
    
    def move_selection_right(self):
        """Sélectionner l'item à droite (colonne suivante)."""
        # Si on est dans la colonne de gauche (colonne 0), aller à droite (colonne 1)
        if self.selected_item % 2 == 0 and self.selected_item + 1 < len(self.shop_items_list):
            self.selected_item += 1
    
    def move_selection_up(self):
        """Sélectionner l'item précédent (rangée précédente)."""
        if self.selected_item >= 2:
            self.selected_item -= 2
    
    def move_selection_down(self):
        """Sélectionner l'item suivant (rangée suivante)."""
        if self.selected_item + 2 < len(self.shop_items_list):
            self.selected_item += 2

    def is_item_sold_out(self, item_name):
        """Retourne True si l'item est en rupture de stock."""
        if not self.player:
            return False
        if item_name != "Multi-Exp":
            return False
        count = self.player.get_item_count(item_name)
        return count is None or count > 0
    
    def buy_item(self):
        """Acheter l'item sélectionné."""
        if not self.player:
            return False, "Erreur: pas de joueur"
        
        item_name = self.shop_items_list[self.selected_item]
        item_info = self.SHOP_ITEMS[item_name]
        price = item_info["price"]

        if self.is_item_sold_out(item_name):
            return False, "Aucun stock"
        
        if self.player.money < price:
            return False, f"Vous n'avez pas assez d'argent! ({self.player.money}${price})"
        
        self.player.money -= price
        self.player.add_item(item_name)
        return True, f"Vous avez acheté {item_name} pour {price}$!"
    
    def draw(self):
        background_color = (200, 220, 200)
        self._display_surf.fill(background_color)
        
        # Titre
        titre = TextBox((0, 10, self.width, 30), text="BOUTIQUE", text_color=(0, 0, 0), font_size=28)
        titre.drawCenter(self._display_surf, 25)
        
        # Afficher l'argent
        money_text = TextBox((0, 50, self.width, 25), text=f"Argent: {self.player.money}$" if self.player else "Argent: ?", text_color=(0, 0, 0), font_size=20)
        money_text.drawCenter(self._display_surf, 62)
        
        # Liste des items en deux colonnes
        col_width = (self.width - 100) // 2
        col_spacing = 20
        item_height = 60
        start_y = 100
        
        for i, item_name in enumerate(self.shop_items_list):
            item_info = self.SHOP_ITEMS[item_name]
            price = item_info["price"]
            desc = item_info["description"]
            is_sold_out = self.is_item_sold_out(item_name)
            
            # Calculer position (2 colonnes)
            row = i // 2
            col = i % 2
            x = 40 + col * (col_width + col_spacing)
            y = start_y + row * item_height
            
            is_selected = (i == self.selected_item)
            bg_color = (150, 200, 150) if is_selected else (180, 210, 180)
            
            # Fond de l'item
            item_rect = pygame.Rect(x, y, col_width, item_height - 5)
            pygame.draw.rect(self._display_surf, bg_color, item_rect, border_radius=4)
            pygame.draw.rect(self._display_surf, (0, 0, 0), item_rect, width=1, border_radius=4)
            
            # Nom de l'item
            item_label = f"{'> ' if is_selected else '  '}{item_name}"
            TextBox((0, 0, col_width - 20, 20), text=item_label, text_color=(0, 0, 0), font_size=14).drawPos(self._display_surf, x + 5, y + 5)

            if is_sold_out:
                font = pygame.font.Font(None, 14)
                text_width, text_height = font.size(item_label)
                line_y = y + 5 + text_height // 2
                pygame.draw.line(
                    self._display_surf,
                    (120, 120, 120),
                    (x + 5, line_y),
                    (x + 5 + text_width, line_y),
                    2,
                )
            
            # Description
            TextBox((0, 0, col_width - 20, 15), text=desc, text_color=(80, 80, 80), font_size=11).drawPos(self._display_surf, x + 5, y + 25)
            
            # Prix aligné à droite
            price_text = "Aucun stock" if is_sold_out else f"{price}$"
            price_color = (120, 120, 120) if is_sold_out else (0, 100, 0)
            price_width = pygame.font.Font(None, 16).size(price_text)[0]
            TextBox((0, 0, col_width - 20, 15), text=price_text, text_color=price_color, font_size=16).drawPos(self._display_surf, x + col_width - price_width - 10, y + 40)
        
        # Instructions
            instructions = TextBox((0, self.height - 40, self.width, 30), text="Gauche/Droite/Haut/Bas: Sélection | Entrée: Acheter | Échap: Retour", text_color=(80, 80, 80), font_size=16)

class InventoryScreen(Screen):
    """Écran d'inventaire où voir et vendre des items."""
    def __init__(self, display_surf, width=640, height=480, player=None):
        super().__init__(display_surf, width, height)
        self.player = player
        self.selected_item = 0
        self.inventory_items = []  # Liste de dicts {"name", "count"}
        self.using_ct = False  # True quand on sélectionne un Pokémon pour CT Random
        self.ct_selected_pokemon = 0  # Index du Pokémon sélectionné pour CT
        self.ct_to_use = None  # Nom de la CT à utiliser
        self.ct_step = "pokemon"  # "pokemon" ou "move"
        self.ct_selected_move = 0
        self.ct_move_data = None
        self.refresh_inventory()
    
    def refresh_inventory(self):
        """Rafraîchit la liste des items de l'inventaire (filtre les items à 0)."""
        self.inventory_items = []
        if self.player:
            # Nettoyer l'inventaire du joueur des items à 0 (None = infini, on garde)
            items_to_remove = [name for name, count in self.player.inventory.items() if count is not None and count <= 0]
            for name in items_to_remove:
                del self.player.inventory[name]
            
            # Construire la liste des items à afficher
            for name, count in self.player.inventory.items():
                if count is None or count > 0:  # Garder les items infinis (None) ou avec quantité > 0
                    self.inventory_items.append({"name": name, "count": count})
    
    def move_selection_up(self):
        """Sélectionner l'item précédent."""
        if self.selected_item > 0:
            self.selected_item -= 1
    
    def move_selection_down(self):
        """Sélectionner l'item suivant."""
        if self.selected_item < len(self.inventory_items) - 1:
            self.selected_item += 1
    
    def sell_item(self):
        """Vendre l'item sélectionné."""
        if not self.player or not self.inventory_items:
            return False, "Vous n'avez rien à vendre"
        
        if self.selected_item >= len(self.inventory_items):
            return False, "Erreur: item invalide"
        
        item_name = self.inventory_items[self.selected_item]["name"]
        
        # Multi-Exp est un objet permanent et ne peut pas être vendu
        if item_name == "Multi-Exp":
            return False, "Le Multi-Exp ne peut pas être vendu !"
        
        # Vérifier si l'item existe à la boutique (pour connaître le prix)
        if item_name not in ShopScreen.SHOP_ITEMS:
            return False, f"Impossible de vendre {item_name}"
        
        # Prix de vente = moitié du prix d'achat
        original_price = ShopScreen.SHOP_ITEMS[item_name]["price"]
        sell_price = original_price // 2
        
        if self.player.remove_item(item_name, 1):
            self.player.money += sell_price
            self.refresh_inventory()
            if self.selected_item >= len(self.inventory_items) and self.selected_item > 0:
                self.selected_item -= 1
            return True, f"Vous avez vendu {item_name} pour {sell_price}$!"
        
        return False, f"Vous n'avez pas de {item_name}"
    
    def use_item(self):
        """Utiliser un item (CT Random ou CT spécifique)."""
        if not self.player or not self.inventory_items:
            return False, "Vous n'avez rien à utiliser"
        
        if self.selected_item >= len(self.inventory_items):
            return False, "Erreur: item invalide"
        
        item_name = self.inventory_items[self.selected_item]["name"]
        
        if item_name == "CT Random":
            move_data = self._get_random_ct_move()
            if not move_data:
                return False, "Aucune capacité disponible"

            ct_item_name = f"CT {move_data['name_fr']}"
            self.player.add_item(ct_item_name, 1)
            if not hasattr(self.player, "ct_moves"):
                self.player.ct_moves = {}
            self.player.ct_moves[ct_item_name] = dict(move_data)
            self.player.remove_item("CT Random", 1)
            self.refresh_inventory()
            return True, f"Vous obtenez {ct_item_name} !"

        if item_name.startswith("CT "):
            if not self.player.equipe:
                return False, "Vous n'avez pas de Pokémon !"

            if not hasattr(self.player, "ct_moves"):
                self.player.ct_moves = {}
            self.ct_move_data = self.player.ct_moves.get(item_name)
            if not self.ct_move_data:
                return False, "CT invalide"

            self.using_ct = True
            self.ct_step = "pokemon"
            self.ct_selected_pokemon = 0
            self.ct_selected_move = 0
            self.ct_to_use = item_name
            return True, "Sélectionnez un Pokémon"
        
        return False, f"{item_name} ne peut pas être utilisé ici"
    
    def teach_ct_move(self):
        """Applique une CT spécifique au Pokémon sélectionné."""
        if not self.player or not self.player.equipe:
            return False, "Erreur: pas de Pokémon"
        
        if self.ct_selected_pokemon >= len(self.player.equipe):
            return False, "Erreur: Pokémon invalide"

        # Étape 1 : sélectionner le Pokémon
        if self.ct_step == "pokemon":
            self.ct_step = "move"
            self.ct_selected_move = 0
            return True, "Sélectionnez une capacité à remplacer"

        # Étape 2 : remplacer la capacité
        pokemon_data = self.player.equipe[self.ct_selected_pokemon]
        pokemon_name = pokemon_data.get("name", "?")

        # Assurer une liste de moves sauvegardée
        if "moves" not in pokemon_data or not pokemon_data["moves"]:
            from pokedex import get_pokemon_moves_by_level
            all_moves = get_pokemon_moves_by_level(pokemon_name, pokemon_data.get("level", 1))
            base_moves = all_moves[-4:] if len(all_moves) >= 4 else all_moves
            pokemon_data["moves"] = []
            for move in base_moves:
                max_pp = calculate_move_pp(move["level"])
                power = calculate_move_power(move["level"])
                pokemon_data["moves"].append({
                    "name": move["name"],
                    "name_fr": move["name_fr"],
                    "type": move["type"],
                    "damage_class": move["damage_class"],
                    "stat_changes": move["stat_changes"],
                    "heal_percent": move["heal_percent"],
                    "level": move["level"],
                    "power": power,
                    "pp": max_pp,
                    "max_pp": max_pp
                })

        if not pokemon_data["moves"]:
            return False, f"{pokemon_name} n'a pas de capacités à remplacer"

        if self.ct_selected_move < 0 or self.ct_selected_move >= len(pokemon_data["moves"]):
            return False, "Capacité invalide"

        new_move = dict(self.ct_move_data or {})
        if not new_move:
            return False, "CT invalide"

        # Empêcher les doublons
        existing_move_names = [m.get("name", "") for m in pokemon_data["moves"]]
        if new_move.get("name", "") in existing_move_names:
            return False, f"{pokemon_name} connaît déjà {new_move.get('name_fr', new_move.get('name', 'cette attaque'))} !"

        level = new_move.get("level", 0)
        max_pp = calculate_move_pp(level)
        power = calculate_move_power(level)
        pokemon_data["moves"][self.ct_selected_move] = {
            "name": new_move.get("name"),
            "name_fr": new_move.get("name_fr", new_move.get("name", "")),
            "type": new_move.get("type", "Normal"),
            "damage_class": new_move.get("damage_class", "physical"),
            "stat_changes": new_move.get("stat_changes", []),
            "heal_percent": new_move.get("heal_percent", 0),
            "level": level,
            "power": power,
            "pp": max_pp,
            "max_pp": max_pp
        }

        # Consommer la CT
        if self.player.remove_item(self.ct_to_use, 1):
            if self.player.get_item_count(self.ct_to_use) <= 0:
                if hasattr(self.player, "ct_moves") and self.ct_to_use in self.player.ct_moves:
                    del self.player.ct_moves[self.ct_to_use]
            self.using_ct = False
            self.ct_step = "pokemon"
            self.ct_to_use = None
            self.ct_move_data = None
            self.refresh_inventory()
            move_name_fr = new_move.get("name_fr", new_move.get("name", "une attaque"))
            return True, f"{pokemon_name} a appris {move_name_fr} !"

        return False, "Erreur lors de la suppression de la CT"

    def _get_random_ct_move(self):
        """Retourne une capacité aléatoire (avec détails) pour CT Random."""
        try:
            if not hasattr(InventoryScreen, "_CT_MOVE_POOL"):
                InventoryScreen._CT_MOVE_POOL = None
            if InventoryScreen._CT_MOVE_POOL is None:
                import json
                from pathlib import Path
                moves_path = DATA_DIR / "pokemon_moves.json"
                if not moves_path.exists():
                    return None
                with open(moves_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                move_set = set()
                for _, p_data in data.items():
                    for move in p_data.get("moves", []):
                        name = move.get("name")
                        if name:
                            move_set.add(name)
                InventoryScreen._CT_MOVE_POOL = sorted(move_set)

            if not InventoryScreen._CT_MOVE_POOL:
                return None

            move_name = random.choice(InventoryScreen._CT_MOVE_POOL)
            from pokedex import get_move_details
            details = get_move_details(move_name)
            return {
                "name": move_name,
                "name_fr": details.get("name_fr", move_name),
                "type": details.get("type", "Normal"),
                "damage_class": details.get("damage_class", "physical"),
                "stat_changes": details.get("stat_changes", []),
                "heal_percent": details.get("heal_percent", 0),
                "level": 0
            }
        except Exception:
            return None
    
    def move_ct_selection_up(self):
        """Naviguer vers le haut dans la sélection de Pokémon."""
        if self.ct_step == "pokemon":
            if self.ct_selected_pokemon > 0:
                self.ct_selected_pokemon -= 1
        elif self.ct_step == "move":
            if self.ct_selected_move > 0:
                self.ct_selected_move -= 1
    
    def move_ct_selection_down(self):
        """Naviguer vers le bas dans la sélection de Pokémon."""
        if self.ct_step == "pokemon":
            if self.ct_selected_pokemon < len(self.player.equipe) - 1:
                self.ct_selected_pokemon += 1
        elif self.ct_step == "move":
            # Nombre de moves affichées selon le Pokémon sélectionné
            pokemon_data = self.player.equipe[self.ct_selected_pokemon] if self.player and self.player.equipe else {}
            move_count = len(pokemon_data.get("moves", []))
            if self.ct_selected_move < max(0, move_count - 1):
                self.ct_selected_move += 1
    
    def draw(self):
        background_color = (220, 200, 220)
        self._display_surf.fill(background_color)
        
        # Si on est en mode sélection CT, afficher les Pokémons
        if self.using_ct:
            self._draw_ct_selection()
        else:
            self._draw_inventory_list()
    
    def _draw_ct_selection(self):
        """Affiche la sélection de Pokémon pour l'utilisation de CT Random."""
        if self.ct_step == "pokemon":
            self._draw_ct_pokemon_selection()
        else:
            self._draw_ct_move_selection()
            return

    def _draw_ct_pokemon_selection(self):
        """Affiche la sélection du Pokémon pour la CT."""
        titre = TextBox((0, 10, self.width, 30), text="Choisir un Pokémon", text_color=(0, 0, 0), font_size=28)
        titre.drawCenter(self._display_surf, 25)
        
        if not self.player or not self.player.equipe:
            empty_text = TextBox((0, 0, self.width, 50), text="Pas de Pokémon", text_color=(100, 100, 100), font_size=20)
            empty_text.drawCenter(self._display_surf, self.height // 2)
            return
        
        # Afficher la liste des Pokémons
        pokemon_height = 60
        start_y = 70
        for i, pokemon_data in enumerate(self.player.equipe):
            is_selected = (i == self.ct_selected_pokemon)
            bg_color = (200, 150, 220) if is_selected else (210, 170, 230)
            
            # Fond du Pokémon
            pokemon_rect = pygame.Rect(40, start_y + i * pokemon_height, self.width - 80, pokemon_height - 5)
            pygame.draw.rect(self._display_surf, bg_color, pokemon_rect, border_radius=4)
            pygame.draw.rect(self._display_surf, (0, 0, 0), pokemon_rect, width=1, border_radius=4)
            
            # Texte du Pokémon
            pokemon_name = pokemon_data.get("name", "?")
            level = pokemon_data.get("level", 1)
            hp = pokemon_data.get("hp", "?")
            pokemon_label = f"{'> ' if is_selected else '  '}{pokemon_name:20} Niv. {level:3d} | HP: {hp}"
            TextBox((0, 0, self.width - 120, 25), text=pokemon_label, text_color=(0, 0, 0), font_size=14).drawPos(self._display_surf, 50, start_y + i * pokemon_height + 5)
        
        # Instructions
        instructions = TextBox((0, self.height - 40, self.width, 30), text="Haut/Bas: Sélection | Entrée: Choisir | Échap: Annuler", text_color=(80, 80, 80), font_size=16)
        instructions.drawCenter(self._display_surf, self.height - 20)

    def _draw_ct_move_selection(self):
        """Affiche la sélection de la capacité à remplacer."""
        titre = TextBox((0, 10, self.width, 30), text="Remplacer une capacité", text_color=(0, 0, 0), font_size=26)
        titre.drawCenter(self._display_surf, 25)

        pokemon_data = self.player.equipe[self.ct_selected_pokemon] if self.player and self.player.equipe else {}
        moves = pokemon_data.get("moves", [])
        if not moves:
            empty_text = TextBox((0, 0, self.width, 50), text="Aucune capacité", text_color=(100, 100, 100), font_size=20)
            empty_text.drawCenter(self._display_surf, self.height // 2)
            return

        item_height = 45
        start_y = 80
        for i, move in enumerate(moves):
            is_selected = (i == self.ct_selected_move)
            bg_color = (200, 150, 220) if is_selected else (210, 170, 230)
            move_rect = pygame.Rect(40, start_y + i * item_height, self.width - 80, item_height - 5)
            pygame.draw.rect(self._display_surf, bg_color, move_rect, border_radius=4)
            pygame.draw.rect(self._display_surf, (0, 0, 0), move_rect, width=1, border_radius=4)

            move_name = move.get("name_fr", move.get("name", "?"))
            move_label = f"{'> ' if is_selected else '  '}{move_name}"
            TextBox((0, 0, self.width - 120, 20), text=move_label, text_color=(0, 0, 0), font_size=14).drawPos(self._display_surf, 50, start_y + i * item_height + 8)

        instructions = TextBox((0, self.height - 40, self.width, 30), text="Haut/Bas: Sélection | Entrée: Remplacer | Échap: Annuler", text_color=(80, 80, 80), font_size=16)
        instructions.drawCenter(self._display_surf, self.height - 20)
    
    def _draw_inventory_list(self):
        """Affiche la liste des items de l'inventaire."""
        # Titre
        titre = TextBox((0, 10, self.width, 30), text="INVENTAIRE", text_color=(0, 0, 0), font_size=28)
        titre.drawCenter(self._display_surf, 25)
        
        # Afficher l'argent et le nombre d'items (espacés sur des lignes différentes)
        money_text = TextBox((0, 50, self.width, 25), text=f"Argent: {self.player.money}$" if self.player else "Argent: ?", text_color=(0, 0, 0), font_size=18)
        money_text.drawCenter(self._display_surf, 62)
        
        items_count = len(self.inventory_items)
        count_text = TextBox((0, 75, self.width, 25), text=f"Items: {items_count}", text_color=(0, 0, 0), font_size=18)
        count_text.drawCenter(self._display_surf, 88)
        
        if not self.inventory_items:
            # Inventaire vide
            empty_text = TextBox((0, 0, self.width, 50), text="Votre inventaire est vide", text_color=(100, 100, 100), font_size=20)
            empty_text.drawCenter(self._display_surf, self.height // 2)
        else:
            # Liste des items
            item_height = 40
            start_y = 110
            for i, item_info in enumerate(self.inventory_items):
                item_name = item_info["name"]
                count = item_info["count"]
                
                is_selected = (i == self.selected_item)
                bg_color = (200, 150, 220) if is_selected else (210, 170, 230)
                
                # Fond de l'item
                item_rect = pygame.Rect(40, start_y + i * item_height, self.width - 80, item_height - 5)
                pygame.draw.rect(self._display_surf, bg_color, item_rect, border_radius=4)
                pygame.draw.rect(self._display_surf, (0, 0, 0), item_rect, width=1, border_radius=4)
                
                # Obtenir le prix d'achat pour afficher le prix de vente
                sell_price = "?"
                if item_name in ShopScreen.SHOP_ITEMS:
                    sell_price = ShopScreen.SHOP_ITEMS[item_name]["price"] // 2
                
                # Texte de l'item
                count_str = "∞" if count is None else str(count)
                item_label = f"{'> ' if is_selected else '  '}{item_name:25} x{count_str}"
                TextBox((0, 0, self.width - 120, 20), text=item_label, text_color=(0, 0, 0), font_size=14).drawPos(self._display_surf, 50, start_y + i * item_height + 2)
                
                # Afficher "Utiliser" pour les CT, sinon prix de vente
                if item_name == "CT Random" or item_name.startswith("CT "):
                    action_text = "Utiliser"
                else:
                    action_text = f"Vendre: {sell_price}$" if sell_price != "?" else "Non vendable"
                TextBox((0, 0, self.width - 120, 15), text=action_text, text_color=(80, 80, 80), font_size=12).drawPos(self._display_surf, 50, start_y + i * item_height + 18)
        
        # Instructions
        instructions = TextBox((0, self.height - 40, self.width, 30), text="Haut/Bas: Sélection | Entrée: Utiliser/Vendre | Échap: Retour", text_color=(80, 80, 80), font_size=16)
        instructions.drawCenter(self._display_surf, self.height - 20)

class MainMenuScreen(Screen):
    """Écran menu principal du jeu."""
    def __init__(self, display_surf, width=640, height=480, player=None):
        super().__init__(display_surf, width, height)
        self.player = player
        self.selected_option = 0
        self.options = ["Continuer", "Boutique", "Inventaire", "Quitter"]
    
    def move_selection_up(self):
        """Sélectionner l'option précédente."""
        if self.selected_option > 0:
            self.selected_option -= 1
    
    def move_selection_down(self):
        """Sélectionner l'option suivante."""
        if self.selected_option < len(self.options) - 1:
            self.selected_option += 1
    
    def get_selected_option(self):
        """Retourne l'option sélectionnée."""
        return self.options[self.selected_option]
    
    def draw(self):
        background_color = (150, 180, 220)
        self._display_surf.fill(background_color)
        
        # Titre
        titre = TitreJeu((0, 0, self.width, 100))
        titre.drawCenter(self._display_surf, 60)
        
        # Afficher l'argent et le niveau de l'équipe
        if self.player and self.player.equipe:
            money_text = TextBox((0, 120, self.width, 25), text=f"Argent: {self.player.money}$ | Équipe: {len(self.player.equipe)}/6", text_color=(0, 0, 0), font_size=18)
            money_text.drawCenter(self._display_surf, 132)
        
        # Menu options
        option_y = 200
        option_height = 50
        for i, option in enumerate(self.options):
            is_selected = (i == self.selected_option)
            bg_color = (100, 150, 200) if is_selected else (150, 180, 220)
            
            # Fond de l'option
            option_rect = pygame.Rect(100, option_y + i * option_height, self.width - 200, option_height - 10)
            pygame.draw.rect(self._display_surf, bg_color, option_rect, border_radius=6)
            pygame.draw.rect(self._display_surf, (0, 0, 0), option_rect, width=2, border_radius=6)
            
            # Texte de l'option
            text_color = (255, 255, 255) if is_selected else (0, 0, 0)
            option_text = TextBox((0, 0, self.width - 200, 30), text=f"{'> ' if is_selected else '  '}{option}", text_color=text_color, font_size=22)
            option_text.drawCenter(self._display_surf, option_y + i * option_height + 15)
        
        # Instructions
        instructions = TextBox((0, self.height - 40, self.width, 30), text="Haut/Bas: Sélection | Entrée: Confirmer", text_color=(80, 80, 80), font_size=16)
        instructions.drawCenter(self._display_surf, self.height - 20)

class ProfileScreen(Screen):
    """Écran pour sélectionner ou créer un profil de joueur."""
    def __init__(self, display_surf, width=640, height=480, save_manager=None):
        super().__init__(display_surf, width, height)
        self.save_manager = save_manager
        self.profiles = []
        self.selected_profile = 0
        self.menu_state = "select"  # "select", "delete_confirm", "delete_confirm2"
        self.profile_to_delete = None
        self.message = ""
        self.refresh_profiles()
    
    def refresh_profiles(self):
        """Rafraîchit la liste des profils."""
        existing = self.save_manager.list_profiles() if self.save_manager else []
        # Montrer les 3 slots (existants ou vides)
        self.profiles = []
        for i in range(3):
            if i < len(existing):
                self.profiles.append(existing[i])
            else:
                self.profiles.append(None)  # Slot vide
    
    def move_selection_up(self):
        """Sélectionner le profil précédent."""
        if self.menu_state == "select":
            if self.selected_profile > 0:
                self.selected_profile -= 1
            self.message = ""
    
    def move_selection_down(self):
        """Sélectionner le profil suivant."""
        if self.menu_state == "select":
            if self.selected_profile < len(self.profiles) - 1:
                self.selected_profile += 1
            self.message = ""
    
    def get_selected_profile(self):
        """Retourne le nom du profil sélectionné ou None si nouveau."""
        return self.profiles[self.selected_profile]
    
    def start_delete_confirmation(self):
        """Démarre la procédure de suppression."""
        profile = self.get_selected_profile()
        if profile:
            self.profile_to_delete = profile
            self.menu_state = "delete_confirm"
            self.message = f"Êtes-vous sûr ? (Y/N)"
    
    def confirm_delete_first(self, confirmed):
        """Première confirmation de suppression."""
        if confirmed:
            self.menu_state = "delete_confirm2"
            self.message = f"Dernière chance ! Supprimer '{self.profile_to_delete}' ? (Y/N)"
        else:
            self.menu_state = "select"
            self.profile_to_delete = None
            self.message = "Suppression annulée"
    
    def confirm_delete_final(self, confirmed):
        """Confirmation finale de suppression."""
        if confirmed:
            if self.save_manager:
                success, msg = self.save_manager.delete_profile(self.profile_to_delete)
                self.message = msg
            self.menu_state = "select"
            self.profile_to_delete = None
            self.refresh_profiles()
            self.selected_profile = min(self.selected_profile, len(self.profiles) - 1)
        else:
            self.menu_state = "select"
            self.profile_to_delete = None
            self.message = "Suppression annulée"
    
    def draw(self):
        background_color = (150, 180, 220)
        self._display_surf.fill(background_color)
        
        # Titre
        titre = TextBox((0, 20, self.width, 50), text="SÉLECTIONNER UN PROFIL", text_color=(0, 0, 0), font_size=28)
        titre.drawCenter(self._display_surf, 50)
        
        # Afficher les 3 slots
        slot_y = 130
        slot_height = 80
        for i in range(3):
            profile = self.profiles[i]
            is_selected = (i == self.selected_profile)
            
            # Couleur de sélection
            bg_color = (100, 150, 200) if is_selected else (180, 210, 240)
            
            # Fond du slot
            slot_rect = pygame.Rect(60, slot_y + i * (slot_height + 20), self.width - 120, slot_height)
            pygame.draw.rect(self._display_surf, bg_color, slot_rect, border_radius=8)
            pygame.draw.rect(self._display_surf, (0, 0, 0), slot_rect, width=2, border_radius=8)
            
            # Contenu du slot
            if profile:
                # Profil existant : afficher ses infos
                info = self.save_manager.get_profile_info(profile) if self.save_manager else None
                if info:
                    name_text = f"{'> ' if is_selected else '  '}{profile}"
                    level_text = f"Starter: {info.get('first_pokemon', '?')} (Niv. {info.get('first_level', 1)})"
                    money_text = f"Argent: {info.get('money', 0)}$ | Équipe: {info.get('team_size', 0)}/6"
                    
                    TextBox((0, 0, self.width - 150, 25), text=name_text, text_color=(0, 0, 0), font_size=18).drawPos(self._display_surf, 80, slot_y + i * (slot_height + 20) + 10)
                    TextBox((0, 0, self.width - 150, 20), text=level_text, text_color=(80, 80, 80), font_size=14).drawPos(self._display_surf, 80, slot_y + i * (slot_height + 20) + 38)
                    TextBox((0, 0, self.width - 150, 20), text=money_text, text_color=(100, 100, 100), font_size=12).drawPos(self._display_surf, 80, slot_y + i * (slot_height + 20) + 58)
            else:
                # Slot vide : nouvelle partie
                name_text = f"{'> ' if is_selected else '  '}[NOUVEAU JEU]"
                TextBox((0, 0, self.width - 150, 30), text=name_text, text_color=(0, 0, 0), font_size=18).drawCenter(self._display_surf, slot_y + i * (slot_height + 20) + 40)
        
        # Messages et instructions
        if self.menu_state == "select":
            if self.message:
                msg_text = TextBox((0, 0, self.width, 25), text=self.message, text_color=(0, 100, 0), font_size=16)
                msg_text.drawCenter(self._display_surf, self.height - 70)
            
            instructions_y = self.height - 45
            instructions = "Haut/Bas: Naviguer | Entrée: Sélectionner | Suppr: Supprimer profil | Échap: Quitter"
            TextBox((0, 0, self.width, 20), text=instructions, text_color=(80, 80, 80), font_size=14).drawCenter(self._display_surf, instructions_y)
        
        elif self.menu_state == "delete_confirm":
            confirmation = TextBox((0, 0, self.width, 30), text=f"Supprimer le profil '{self.profile_to_delete}' ?", text_color=(200, 0, 0), font_size=18)
            confirmation.drawCenter(self._display_surf, self.height - 100)
            
            msg_text = TextBox((0, 0, self.width, 25), text=self.message, text_color=(200, 0, 0), font_size=16)
            msg_text.drawCenter(self._display_surf, self.height - 60)
            
            instructions = "Y: Oui | N: Non"
            TextBox((0, 0, self.width, 20), text=instructions, text_color=(80, 80, 80), font_size=14).drawCenter(self._display_surf, self.height - 30)
        
        elif self.menu_state == "delete_confirm2":
            confirmation = TextBox((0, 0, self.width, 30), text=f"VRAIMENT supprimer '{self.profile_to_delete}' ?", text_color=(200, 0, 0), font_size=18)
            confirmation.drawCenter(self._display_surf, self.height - 100)
            
            msg_text = TextBox((0, 0, self.width, 25), text=self.message, text_color=(200, 0, 0), font_size=16)
            msg_text.drawCenter(self._display_surf, self.height - 60)
            
            instructions = "Y: Supprimer définitivement | N: Annuler"
            TextBox((0, 0, self.width, 20), text=instructions, text_color=(80, 80, 80), font_size=14).drawCenter(self._display_surf, self.height - 30)
