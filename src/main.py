# python3 -m pip install -U pygame==2.6.0
# Ne pas utiliser python 3.14 car pygame n'est pas encore compatible

import pygame
from pygame.locals import *
from player import Player
from screen import *
from pokemon import Pokemon
from pokedex import POKEMON_DATA, get_evolution, create_pokemon, get_pokemon_moves_by_level
import items
from battle_logic import calculate_move_pp, calculate_move_power
from save_manager import SaveManager
import threading

class App:
    def __init__(self):
        self.running = True
        self._display_surf = None
        self.current_screen = "profiles"  # Commencer par la sélection de profil
        self.size = self.width, self.height = 640, 480
        self.player = Player(None, [], "Default Profile")
        self.title = "Pokemon Remake"
        self.save_manager = SaveManager()
        self.selected_profile = None
        self.pending_battle_key = None

    def _persist_battle_results(self, exp_gain):
        """Met à jour l'équipe et sauvegarde l'état après un combat gagné."""
        if self.player and self.player.equipe:
            self._sync_active_pokemon_state()

            # Distribuer l'XP aux autres pokémons de l'équipe (50% de l'XP)
            team_exp = int(exp_gain * 0.5)
            for i in range(1, len(self.player.equipe)):
                entry = self.player.equipe[i]
                overrides = {
                    "pv": entry.get("hp", 10),
                    "attaque": entry.get("attack", 5),
                    "defense": entry.get("defense", 5),
                    "vitesse": entry.get("speed", 5),
                    "exp": entry.get("exp", 0),
                }
                saved_exp_to_next = entry.get("exp_to_next")
                if saved_exp_to_next is not None:
                    overrides["exp_to_next"] = saved_exp_to_next

                temp_pokemon = create_pokemon(
                    entry.get("name", "Rattata"),
                    niveau=entry.get("level", 1),
                    use_raw_stats=True,
                    **overrides,
                )

                old_current_hp = entry.get("current_hp", entry.get("hp", 0))
                level_gains = temp_pokemon.gain_exp(team_exp)

                entry["level"] = temp_pokemon.level
                entry["hp"] = temp_pokemon.hp
                entry["attack"] = temp_pokemon.attack
                entry["defense"] = temp_pokemon.defense
                entry["speed"] = temp_pokemon.speed
                entry["exp"] = temp_pokemon.exp
                entry["exp_to_next"] = temp_pokemon.exp_to_next

                if level_gains:
                    total_hp_gain = sum(g.get("hp", 0) for g in level_gains)
                    entry["current_hp"] = min(old_current_hp + total_hp_gain, temp_pokemon.hp)
                else:
                    entry["current_hp"] = old_current_hp

                current_moves = self.battle_screen.load_pokemon_moves(
                    temp_pokemon,
                    saved_moves=entry.get("moves"),
                )
                refused_moves = list(entry.get("refused_moves", []))
                forgotten_moves = list(entry.get("forgotten_moves", []))

                new_move = self._check_new_moves_for(temp_pokemon, current_moves, refused_moves, forgotten_moves)
                if new_move:
                    if len(current_moves) < 4:
                        current_moves.append(self._build_move_entry(new_move))
                    else:
                        replaced = current_moves[0]
                        current_moves[0] = self._build_move_entry(new_move)
                        old_move_key = replaced.get("name")
                        if old_move_key and old_move_key not in forgotten_moves:
                            forgotten_moves.append(old_move_key)

                entry["moves"] = [dict(m) for m in current_moves]
                entry["refused_moves"] = refused_moves
                entry["forgotten_moves"] = forgotten_moves

        self.save_current_profile()

    def _build_move_entry(self, move):
        max_pp = calculate_move_pp(move["level"])
        power = calculate_move_power(move["level"])
        return {
            "name": move["name"],
            "name_fr": move.get("name_fr", move["name"].replace("-", " ").title()),
            "type": move.get("type", "Normal"),
            "damage_class": move.get("damage_class", "physical"),
            "stat_changes": move.get("stat_changes", []),
            "heal_percent": move.get("heal_percent", 0),
            "level": move["level"],
            "power": power,
            "pp": max_pp,
            "max_pp": max_pp,
        }

    def _check_new_moves_for(self, pokemon, current_moves, refused_moves, forgotten_moves):
        """Vérifie si un Pokémon peut apprendre une nouvelle capacité (non refusée/oubliée)."""
        all_moves = get_pokemon_moves_by_level(pokemon.name, pokemon.level)
        current_move_names = [move["name"] for move in current_moves]
        new_moves = [
            move for move in all_moves
            if move["level"] == pokemon.level
            and move["name"] not in current_move_names
            and move["name"] not in refused_moves
            and move["name"] not in forgotten_moves
        ]
        if new_moves:
            return sorted(new_moves, key=lambda m: m["level"])[-1]
        return None

    def _sync_active_pokemon_state(self):
        """Synchronise le Pokémon actif du combat vers l'équipe."""
        if not self.player or not self.player.equipe or not self.battle_screen.player_pokemon:
            return

        updated = self.player.equipe[0]
        updated["name"] = self.battle_screen.player_pokemon.name
        updated["level"] = self.battle_screen.player_pokemon.level
        updated["hp"] = self.battle_screen.player_pokemon.hp
        updated["attack"] = self.battle_screen.player_pokemon.attack
        updated["defense"] = self.battle_screen.player_pokemon.defense
        updated["speed"] = self.battle_screen.player_pokemon.speed
        updated["exp"] = self.battle_screen.player_pokemon.exp
        updated["exp_to_next"] = self.battle_screen.player_pokemon.exp_to_next
        updated["refused_moves"] = list(self.battle_screen.refused_moves)
        updated["forgotten_moves"] = list(self.battle_screen.forgotten_moves)
        updated["moves"] = [dict(m) for m in self.battle_screen.player_moves]
        updated["current_hp"] = int(self.battle_screen.player_current_hp)

    def _handle_player_faint(self):
        """Gère le K.O. du Pokémon actif et ouvre le menu de switch si possible."""
        if not self.player or not self.player.equipe:
            return False

        # Marquer le Pokémon actif comme K.O.
        self.battle_screen.player_current_hp = 0
        self.player.equipe[0]["current_hp"] = 0

        alive_indices = []
        for i, p in enumerate(self.player.equipe):
            if i == 0:
                continue
            current_hp = p.get("current_hp", p.get("hp", 0))
            if current_hp > 0:
                alive_indices.append(i)

        if not alive_indices:
            return False

        if self.battle_screen.player_pokemon:
            self.battle_screen.add_to_log(f"{self.battle_screen.player_pokemon.name} est K.O.!")

        self.battle_screen.fainted_index = 0
        self.battle_screen.skip_enemy_attack_after_switch = True
        self.battle_screen.forced_switch = True  # Forcer le changement
        self.battle_screen.show_switch_menu()
        self.battle_screen.switch_index = alive_indices[0]
        self.battle_screen.enemy_attack_pending = False
        return True

    def _heal_team_full(self):
        """Soigne toute l'équipe (PV et PP max)."""
        if not self.player or not self.player.equipe:
            return

        for entry in self.player.equipe:
            entry["current_hp"] = entry.get("hp", 0)
            moves = entry.get("moves")
            if moves:
                for move in moves:
                    level = move.get("level", 0)
                    max_pp = move.get("max_pp", calculate_move_pp(level))
                    move["max_pp"] = max_pp
                    move["pp"] = max_pp

        if self.battle_screen and self.battle_screen.player_pokemon:
            self.battle_screen.player_current_hp = self.battle_screen.player_pokemon.hp
            for move in self.battle_screen.player_moves:
                max_pp = move.get("max_pp", move.get("pp", 0))
                move["max_pp"] = max_pp
                move["pp"] = max_pp

    def on_init(self):
        pygame.init()
        self._window_surf = pygame.display.set_mode(self.size, pygame.HWSURFACE | pygame.RESIZABLE)
        self._display_surf = pygame.Surface(self.size)
        self.nothing_screen = NothingScreen(self._display_surf, self.width, self.height)
        self.profile_screen = ProfileScreen(self._display_surf, self.width, self.height, save_manager=self.save_manager)
        self.intro_screen = IntroScreen(self._display_surf, self.width, self.height)
        self.starter_screen = StarterScreen(self._display_surf, self.width, self.height)
        self.menu_screen = MenuScreen(self._display_surf, self.width, self.height)
        self.team_screen = TeamScreen(self._display_surf, self.width, self.height, player=self.player)
        self.fading_screen = FadingScreen(self._display_surf, self.width, self.height)
        self.pokemon_sauvage_screen = PokemonSauvage(self._display_surf, self.width, self.height, player=self.player)
        self.battle_screen = BattleScreen(self._display_surf, self.width, self.height, player=self.player)
        self.learn_move_screen = LearnMoveScreen(self._display_surf, self.width, self.height)
        self.main_menu_screen = MainMenuScreen(self._display_surf, self.width, self.height, player=self.player)
        self.shop_screen = ShopScreen(self._display_surf, self.width, self.height, player=self.player)
        self.inventory_screen = InventoryScreen(self._display_surf, self.width, self.height, player=self.player)
        self.running = True
        self.is_fading = False

    def on_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.VIDEORESIZE:
            self._window_surf = pygame.display.set_mode((event.w, event.h), pygame.HWSURFACE | pygame.RESIZABLE)
        elif event.type == pygame.KEYDOWN:
            # Ignorer les touches pendant les chargements pour éviter qu'elles soient mises en attente
            if self.current_screen in ["fading_to_wild", "fading_to_battle"]:
                return
            
            if self.current_screen == "profiles":
                if event.key == pygame.K_UP:
                    self.profile_screen.move_selection_up()
                elif event.key == pygame.K_DOWN:
                    self.profile_screen.move_selection_down()
                elif event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER:
                    # Sélectionner un profil
                    profile = self.profile_screen.get_selected_profile()
                    if profile:
                        # Charger profil existant
                        success, data = self.save_manager.load_profile(profile)
                        if success:
                            self.player = Player(None, data.get("equipe", []), profile)
                            self.player.money = data.get("money", 1000)
                            self.player.inventory = data.get("inventory", {})
                            self.player.ct_moves = data.get("ct_moves", {})
                            # Mettre à jour tous les écrans avec le nouveau joueur
                            self.team_screen.player = self.player
                            self.pokemon_sauvage_screen.player = self.player
                            self.battle_screen.player = self.player
                            self.main_menu_screen.player = self.player
                            self.shop_screen.player = self.player
                            self.inventory_screen.player = self.player
                            self.inventory_screen.refresh_inventory()
                            # Précharger les images de l'équipe pour accélérer les combats
                            self._preload_team_assets()
                            self.current_screen = "menu"
                    else:
                        # Nouveau profil : créer avec le starter
                        # Utiliser le nom du slot (Profil 1, 2 ou 3)
                        slot_num = self.profile_screen.selected_profile + 1
                        profile_name = f"Profil {slot_num}"
                        self.player = Player(None, [], profile_name)
                        self.current_screen = "intro"
                elif event.key == pygame.K_DELETE:
                    # Demander confirmation de suppression
                    profile = self.profile_screen.get_selected_profile()
                    if profile:
                        self.profile_screen.start_delete_confirmation()
                elif event.key == pygame.K_ESCAPE:
                    self.running = False
                elif self.profile_screen.menu_state == "delete_confirm":
                    if event.key == pygame.K_y:
                        self.profile_screen.confirm_delete_first(True)
                    elif event.key == pygame.K_n:
                        self.profile_screen.confirm_delete_first(False)
                elif self.profile_screen.menu_state == "delete_confirm2":
                    if event.key == pygame.K_y:
                        self.profile_screen.confirm_delete_final(True)
                    elif event.key == pygame.K_n:
                        self.profile_screen.confirm_delete_final(False)
            
            elif self.current_screen == "intro":
                self.current_screen = "starter"
            elif self.current_screen == "starter":
                if self.starter_screen.selected_starter is None:
                    if event.key == pygame.K_1:
                        self.starter_screen.set_selected("Vipélierre")
                    elif event.key == pygame.K_2:
                        self.starter_screen.set_selected("Tiplouf")
                    elif event.key == pygame.K_3:
                        self.starter_screen.set_selected("Feunnec")
                else:
                    if event.key == pygame.K_y:
                        selected = self.starter_screen.selected_starter
                        if selected == "Vipélierre":
                            pokemon = self.starter_screen.starterPlante
                        elif selected == "Tiplouf":
                            pokemon = self.starter_screen.starterEau
                        elif selected == "Feunnec":
                            pokemon = self.starter_screen.starterFeu
                        pokemon_dict = {
                            "name": pokemon.name,
                            "level": pokemon.level,
                            "type": pokemon.p_type,
                            "hp": pokemon.hp,
                            "attack": pokemon.attack,
                            "defense": pokemon.defense,
                            "speed": pokemon.speed,
                            "image_path": pokemon.image_path,
                            "exp": pokemon.exp,
                            "exp_to_next": pokemon.exp_to_next,
                        }
                        self.player.add_pokemon(pokemon_dict)
                        # Sauvegarder le profil avec le starter
                        self.save_current_profile()
                        print(f"Vous avez choisi {selected} !")
                        self.current_screen = "menu"  # Aller au menu après avoir choisi le starter
                    elif event.key == pygame.K_n:
                        self.starter_screen.set_selected(None)
            elif self.current_screen == "menu":
                if event.key == pygame.K_UP:
                    self.menu_screen.move_selection_up()
                elif event.key == pygame.K_DOWN:
                    self.menu_screen.move_selection_down()
                elif event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER:
                    selected_option = self.menu_screen.get_selected_option()
                    print(f"Option sélectionnée : {selected_option}")
                    
                    if selected_option == "Pokémon Sauvage":
                        # Vérifier que le joueur a au moins un pokémon
                        if not self.player or not self.player.equipe:
                            print("Erreur : Vous n'avez pas de pokémon !")
                            return
                        print("Recherche d'un Pokémon sauvage...")
                        # Démarrer le fondu et le chargement
                        self.fading_screen.start_fade_in()
                        self.is_fading = True
                        self.current_screen = "fading_to_wild"
                        self.pokemon_sauvage_screen.start_encounter()
                    elif selected_option == "Pokémon Aléatoire":
                        # Vérifier que le joueur a au moins un pokémon
                        if not self.player or not self.player.equipe:
                            print("Erreur : Vous n'avez pas de pokémon !")
                            return
                        # Démarrer un combat aléatoire (tirage parmi les 111 pokémons initiaux)
                        import random
                        species_list = list(POKEMON_DATA.keys())[:111]
                        if not species_list:
                            print("Erreur : aucune espèce disponible !")
                            return
                        random_species = random.choice(species_list)
                        random_level = random.randint(1, 100)
                        wild_pokemon = create_pokemon(random_species, niveau=random_level)
                        self.pokemon_sauvage_screen.wild_pokemon = wild_pokemon
                        self.fading_screen.start_fade_in()
                        self.is_fading = True
                        self.current_screen = "fading_to_battle"
                    elif selected_option == "Équipe":
                        self.current_screen = "team"
                    elif selected_option == "Boutique":
                        print("Ouverture de la boutique...")
                        self.shop_screen.selected_item = 0
                        self.current_screen = "shop"
                    elif selected_option == "Inventaire":
                        print("Ouverture de l'inventaire...")
                        self.inventory_screen.refresh_inventory()
                        self.inventory_screen.selected_item = 0
                        self.current_screen = "inventory"
            elif self.current_screen == "team":
                if event.key == pygame.K_UP:
                    self.team_screen.move_selection_up()
                elif event.key == pygame.K_DOWN:
                    self.team_screen.move_selection_down()
                elif event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER:
                    self.team_screen.select_as_active()
                elif event.key == pygame.K_ESCAPE:
                    self.current_screen = "menu"
            elif self.current_screen == "wild_pokemon":
                if event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER:
                    # Démarrer le fondu vers le combat
                    self.fading_screen.start_fade_in()
                    self.current_screen = "fading_to_battle"
                elif event.key == pygame.K_ESCAPE:
                    # Retourner au menu
                    self.current_screen = "menu"
            elif self.current_screen == "battle":
                # Ignorer les entrées si une animation de capture est en cours
                if self.battle_screen.capture_animation_active:
                    return

                if self.battle_screen.enemy_attack_pending or self.battle_screen.attack_animation.is_active:
                    self.pending_battle_key = event.key
                    return
                
                # Gérer le pop-up d'apprentissage de capacité si actif
                if self.learn_move_screen.is_active:
                    if event.key == pygame.K_y or event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER:
                        # Accepter d'apprendre la capacité
                        if not self.learn_move_screen.show_replace_menu:
                            # Passer au menu de remplacement
                            self.learn_move_screen.show_replace_menu = True
                            self.learn_move_screen.selected_slot = 0
                        else:
                            # Remplacer la capacité sélectionnée
                            if self.learn_move_screen.selected_slot is not None:
                                self.battle_screen.replace_move(
                                    self.learn_move_screen.selected_slot,
                                    self.learn_move_screen.new_move
                                )
                                if self.player and self.player.equipe:
                                    self.player.equipe[0]["moves"] = [dict(m) for m in self.battle_screen.player_moves]
                                    self.save_current_profile()
                                self.battle_screen.add_to_log(f"{self.battle_screen.player_pokemon.name} a appris {self.learn_move_screen.new_move['name_fr']}!")
                                self.learn_move_screen.close()
                                # Retourner au menu principal
                                self.battle_screen.show_main_menu()
                    elif event.key == pygame.K_n or event.key == pygame.K_ESCAPE:
                        # Refuser d'apprendre ou revenir en arrière
                        if self.learn_move_screen.show_replace_menu:
                            self.learn_move_screen.show_replace_menu = False
                            self.learn_move_screen.selected_slot = None
                        else:
                            # Ajouter la capacité à la liste des refusées
                            self.battle_screen.refused_moves.append(self.learn_move_screen.new_move['name'])
                            self.battle_screen.add_to_log(f"{self.battle_screen.player_pokemon.name} n'a pas appris {self.learn_move_screen.new_move['name_fr']}.")
                            self.learn_move_screen.close()
                            # Retourner au menu principal
                            self.battle_screen.show_main_menu()
                    elif event.key == pygame.K_UP:
                        self.learn_move_screen.move_selection("up")
                    elif event.key == pygame.K_DOWN:
                        self.learn_move_screen.move_selection("down")
                    return
                
                if event.key == pygame.K_UP:
                    if self.battle_screen.current_menu == "release":
                        # Navigation dans le menu de relâchement
                        if self.player and self.player.equipe:
                            self.battle_screen.release_index = (self.battle_screen.release_index - 1) % len(self.player.equipe)
                    else:
                        self.battle_screen.move_selection_up()
                elif event.key == pygame.K_DOWN:
                    if self.battle_screen.current_menu == "release":
                        # Navigation dans le menu de relâchement
                        if self.player and self.player.equipe:
                            self.battle_screen.release_index = (self.battle_screen.release_index + 1) % len(self.player.equipe)
                    else:
                        self.battle_screen.move_selection_down()
                elif event.key == pygame.K_LEFT:
                    self.battle_screen.move_selection_left()
                elif event.key == pygame.K_RIGHT:
                    self.battle_screen.move_selection_right()
                elif event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER:
                    # Si on attend la validation des messages de victoire
                    if self.battle_screen.waiting_for_input:
                        if self.battle_screen.next_victory_message():
                            self._heal_team_full()
                            # Tous les messages affichés, sauvegarder et retour au menu
                            self.save_current_profile()
                            self.current_screen = "menu"
                        return

                    if self.battle_screen.current_menu == "release":
                        captured = self.battle_screen.captured_pending
                        if not captured or not self.player or not self.player.equipe:
                            self.battle_screen.show_main_menu()
                            return

                        idx = self.battle_screen.release_index
                        if 0 <= idx < len(self.player.equipe):
                            released = self.player.equipe.pop(idx)
                            self.player.add_pokemon(captured)
                            self.battle_screen.add_to_log(f"{released.get('name', 'Un Pokémon')} a été relâché.")
                            self.battle_screen.add_to_log(f"{captured.get('name', 'Le Pokémon capturé')} a été ajouté à l'équipe !")
                            self._sync_active_pokemon_state()
                            self.save_current_profile()

                        self.battle_screen.captured_pending = None
                        self.battle_screen.show_main_menu()

                        victory_msgs = [f"Vous avez capturé {self.battle_screen.wild_pokemon.name} !"]
                        self.battle_screen.show_victory_messages(victory_msgs)
                        return
                    
                    if self.battle_screen.current_menu == "main":
                        selected_action = self.battle_screen.get_selected_action()
                        print(f"Action sélectionnée : {selected_action}")
                        
                        if selected_action == "Attaquer":
                            # Afficher le menu des capacités
                            self.battle_screen.show_moves_menu()
                        elif selected_action == "Fuir":
                            self.battle_screen.add_to_log("Vous avez fui le combat!")
                            self._heal_team_full()
                            self._sync_active_pokemon_state()
                            self.save_current_profile()
                            self.current_screen = "menu"
                        elif selected_action == "Sac":
                            # Ouvrir l'inventaire en combat
                            self.battle_screen.show_inventory_menu()
                        elif selected_action == "Pokémon":
                            # Ouvrir le menu de changement d'équipe en combat
                            self.battle_screen.show_switch_menu()
                    
                    elif self.battle_screen.current_menu == "moves":
                        # Exécuter l'attaque sélectionnée
                        selected_move = self.battle_screen.player_moves[self.battle_screen.selected_move]
                        
                        # Vérifier que la capacité a encore des PP
                        if selected_move["pp"] <= 0:
                            self.battle_screen.add_to_log(f"{selected_move['name']} n'a plus de PP !")
                        else:
                            damage = self.battle_screen.use_move(
                                self.battle_screen.player_pokemon,
                                self.battle_screen.wild_pokemon,
                                selected_move,
                                attacker_is_player=True
                            )

                            # Vérifier si le Pokémon sauvage est KO
                            if self.battle_screen.wild_current_hp <= 0:
                                self.battle_screen.add_to_log(f"{self.battle_screen.wild_pokemon.name} est K.O.!")
                                
                                # Préparer les messages de victoire
                                victory_msgs = []
                                victory_msgs.append(f"{self.battle_screen.player_pokemon.name} a vaincu {self.battle_screen.wild_pokemon.name} !")
                                
                                # Donner de l'XP au Pokémon du joueur (rare/évolution influencent)
                                base_gain = self.battle_screen.wild_pokemon.level * 40
                                multiplier = exp_multiplier_for_species(self.battle_screen.wild_pokemon.name)
                                exp_gain = int(base_gain * multiplier)
                                
                                # Appliquer le bonus Multi-Exp si actif
                                if self.battle_screen.multi_exp_active:
                                    exp_gain = int(exp_gain * 1.3)  # +30% d'XP
                                
                                level_gains = self.battle_screen.player_pokemon.gain_exp(exp_gain)
                                
                                victory_msgs.append(f"Il a remporté {exp_gain} XP !")
                                
                                # Donner de l'argent au joueur (peu pour bas level, plus pour haut level)
                                money_gain = self.battle_screen.wild_pokemon.level * 50
                                self.player.money += money_gain
                                victory_msgs.append(f"Vous avez gagné {money_gain}$ !")
                                
                                if level_gains:
                                    for gains in level_gains:
                                        victory_msgs.append(
                                            f"{self.battle_screen.player_pokemon.name} monte au niveau {gains['level']} !"
                                        )
                                        victory_msgs.append(
                                            f"PV +{gains['hp']} | Att +{gains['attack']} | Def +{gains['defense']} | Vit +{gains['speed']}"
                                        )
                                        print(
                                            f"[LEVEL UP] {self.battle_screen.player_pokemon.name} niveau {gains['level']} : "
                                            f"PV +{gains['hp']} Att +{gains['attack']} Def +{gains['defense']} Vit +{gains['speed']}"
                                        )
                                        # Augmenter aussi les HP actuels pour garder le ratio
                                        self.battle_screen.player_current_hp = min(
                                            self.battle_screen.player_current_hp + gains['hp'],
                                            self.battle_screen.player_pokemon.hp
                                        )
                                    
                                    # Vérifier si le Pokémon peut évoluer
                                    evolution_name = get_evolution(
                                        self.battle_screen.player_pokemon.name,
                                        self.battle_screen.player_pokemon.level,
                                        trigger='level'
                                    )
                                    
                                    if evolution_name:
                                        victory_msgs.append(f"Quoi ? {self.battle_screen.player_pokemon.name} évolue !")
                                        old_name = self.battle_screen.player_pokemon.name
                                        
                                        # Créer la nouvelle évolution en conservant les stats actuelles
                                        evolved_pokemon = create_pokemon(
                                            evolution_name,
                                            niveau=self.battle_screen.player_pokemon.level,
                                            pv=self.battle_screen.player_pokemon.hp,
                                            attaque=self.battle_screen.player_pokemon.attack,
                                            defense=self.battle_screen.player_pokemon.defense,
                                            vitesse=self.battle_screen.player_pokemon.speed,
                                            exp=self.battle_screen.player_pokemon.exp,
                                            use_raw_stats=True
                                        )
                                        
                                        # Remplacer le Pokémon du joueur
                                        self.battle_screen.player_pokemon = evolved_pokemon
                                        victory_msgs.append(f"{old_name} est devenu {evolution_name} !")
                                    
                                    # Vérifier si le Pokémon peut apprendre une nouvelle capacité
                                    new_move = self.battle_screen.check_new_moves(self.battle_screen.player_pokemon)
                                    if new_move:
                                        if len(self.battle_screen.player_moves) < 4:
                                            # Il y a une nouvelle capacité et de la place pour l'ajouter
                                            # Ajouter automatiquement la capacité
                                            self.learn_move_screen.current_moves = self.battle_screen.player_moves
                                            self.learn_move_screen.add_move(new_move)
                                            self.battle_screen.player_moves = self.learn_move_screen.current_moves
                                            victory_msgs.append(f"{self.battle_screen.player_pokemon.name} a appris {new_move['name_fr']}!")
                                        else:
                                            # Il y a une nouvelle capacité mais pas de place, afficher le pop-up
                                            victory_msgs.append(f"{self.battle_screen.player_pokemon.name} peut apprendre {new_move['name_fr']}!")
                                            self._persist_battle_results(exp_gain)
                                            self.battle_screen.show_victory_messages(victory_msgs)
                                            # Afficher le pop-up d'apprentissage après les messages
                                            self.learn_move_screen.open(
                                                self.battle_screen.player_pokemon.name,
                                                new_move,
                                                self.battle_screen.player_moves
                                            )
                                            return

                                # Persister l'état du joueur après combat
                                self._persist_battle_results(exp_gain)
                                # Afficher les messages de victoire
                                self.battle_screen.show_victory_messages(victory_msgs)
                            # else : attente du délai avant l'attaque de l'adversaire (géré dans on_loop)
                    elif self.battle_screen.current_menu == "inventory":
                        # Utiliser l'item sélectionné
                        idx = self.battle_screen.inventory_index
                        items_list = self.battle_screen.inventory_items
                        if not items_list or idx < 0 or idx >= len(items_list):
                            return
                        item = items_list[idx]
                        name = item.get("name")
                        
                        # Multi-Exp ne peut pas être utilisé en combat (objet permanent)
                        if name == "Multi-Exp":
                            self.battle_screen.add_to_log("Le Multi-Exp est un objet permanent !")
                            return

                        if name == "Rappel":
                            self.battle_screen.pending_item_target = "Rappel"
                            self.battle_screen.pending_item_target_requires_ko = True
                            self.battle_screen.show_switch_menu()
                            return

                        # Tenter d'appliquer l'effet (retourne tuple: used, capture_success)
                        used, capture_success = items.apply_item_effect(self.battle_screen, name)
                        
                        # Fermer le sac immédiatement après utilisation
                        if used:
                            self.battle_screen.show_main_menu()
                            
                            # Enlever un item du joueur (si applicable)
                            if self.player.get_item_count(name) is not None:
                                self.player.remove_item(name, 1)

                            # Mettre à jour l'animation de pokéball en boucle principale
                            # Attendre que l'animation de pokéball se termine avant l'action suivante
                            if name in ("Pokéball", "PokeBall", "Poke ball", "Superball", "Hyperball", "Masterball"):
                                # Annuler toute attaque adverse en attente pendant l'animation de capture
                                self.battle_screen.enemy_attack_pending = False
                                # Attendre animation (sera gérée dans on_loop)
                                pass
                            else:
                                # Après usage (potion etc.) l'adversaire attaque immédiatement
                                self.battle_screen.wild_pokemon_turn()
                                
                                # Vérifier KO du joueur
                                if self.battle_screen.player_current_hp <= 0:
                                    if not self._handle_player_faint():
                                        self.battle_screen.player_current_hp = 0
                                        self._sync_active_pokemon_state()
                                        if self.battle_screen.player_pokemon:
                                            self.battle_screen.add_to_log(f"{self.battle_screen.player_pokemon.name} est K.O.!")
                                            defeat_msgs = []
                                            defeat_msgs.append(f"{self.battle_screen.player_pokemon.name} a été vaincu par {self.battle_screen.wild_pokemon.name}...")
                                            defeat_msgs.append("Vous avez perdu le combat...")
                                            self.battle_screen.show_victory_messages(defeat_msgs)
                                else:
                                    self.battle_screen.show_main_menu()
                    elif self.battle_screen.current_menu == "switch":
                        if self.battle_screen.pending_item_target == "Rappel":
                            idx = self.battle_screen.switch_index
                            equipe = self.player.equipe
                            if not equipe or idx < 0 or idx >= len(equipe):
                                return

                            target_entry = equipe[idx]
                            max_hp = target_entry.get("hp", 0)
                            current_hp = target_entry.get("current_hp", max_hp)
                            if current_hp > 0:
                                self.battle_screen.add_to_log("Ce Pokémon n'est pas K.O.!")
                                return

                            healed = max(1, int(max_hp * 0.5))
                            new_hp = min(max_hp, current_hp + healed)
                            target_entry["current_hp"] = new_hp
                            if idx == 0:
                                self.battle_screen.player_current_hp = new_hp

                            self.battle_screen.add_to_log(f"{target_entry.get('name', '?')} récupère {new_hp}/{max_hp} PV !")

                            if self.player.get_item_count("Rappel") is not None:
                                self.player.remove_item("Rappel", 1)

                            self.battle_screen.pending_item_target = None
                            self.battle_screen.pending_item_target_requires_ko = False
                            self.battle_screen.show_main_menu()

                            self.battle_screen.enemy_attack_pending = True
                            self.battle_screen.enemy_attack_delay = 60
                            return

                        # Changement immédiat de Pokémon en combat : Entrée suffit.
                        idx = self.battle_screen.switch_index
                        equipe = self.player.equipe
                        if not equipe or idx < 0 or idx >= len(equipe):
                            return

                        # Si déjà actif, ne rien faire
                        if idx == 0:
                            self.battle_screen.add_to_log(f"{equipe[0]['name']} est déjà en combat !")
                            self.battle_screen.show_main_menu()
                            return

                        selected_entry = equipe[idx]
                        # Vérifier si le pokémon cible est K.O.
                        selected_current_hp = selected_entry.get("current_hp", selected_entry.get("hp", 0))
                        if selected_current_hp <= 0:
                            self.battle_screen.add_to_log(f"Impossible ! {selected_entry['name']} est K.O.")
                            return

                        # Sauvegarder l'état du pokémon actif avant l'échange
                        self._sync_active_pokemon_state()

                        # Effectuer l'échange (placer le sélectionné en tête)
                        equipe[0], equipe[idx] = equipe[idx], equipe[0]

                        # Créer le Pokémon actif à partir de l'entrée d'équipe
                        overrides = {
                            "pv": equipe[0]["hp"],
                            "attaque": equipe[0]["attack"],
                            "defense": equipe[0]["defense"],
                            "vitesse": equipe[0]["speed"],
                            "exp": equipe[0].get("exp", 0),
                        }
                        saved_exp_to_next = equipe[0].get("exp_to_next")
                        if saved_exp_to_next is not None:
                            overrides["exp_to_next"] = saved_exp_to_next

                        # Remplacer le pokémon du combat
                        self.battle_screen.player_pokemon = create_pokemon(
                            equipe[0]["name"],
                            niveau=equipe[0]["level"],
                            use_raw_stats=True,
                            **overrides,
                        )
                        # Restaurer les HP courants stockés dans l'équipe
                        self.battle_screen.player_current_hp = int(equipe[0].get("current_hp", equipe[0].get("hp", self.battle_screen.player_pokemon.hp)))

                        self.battle_screen.player_moves = self.battle_screen.load_pokemon_moves(
                            self.battle_screen.player_pokemon,
                            saved_moves=equipe[0].get("moves")
                        )
                        self.battle_screen.add_to_log(f"Allez, {self.battle_screen.player_pokemon.name} !")

                        # Fermer instantanément le menu de switch
                        self.battle_screen.show_main_menu()
                        self.battle_screen.fainted_index = None
                        self.battle_screen.forced_switch = False  # Réinitialiser le flag

                        skip_attack = self.battle_screen.skip_enemy_attack_after_switch
                        self.battle_screen.skip_enemy_attack_after_switch = False

                        if not skip_attack:
                            # Après le changement, l'adversaire attaque avec un délai
                            self.battle_screen.enemy_attack_pending = True
                            self.battle_screen.enemy_attack_delay = 60

                        # Mettre à jour l'entrée d'équipe avec les HP/XP/stats courantes
                        if self.battle_screen.player_pokemon:
                            equipe[0]["name"] = self.battle_screen.player_pokemon.name
                            equipe[0]["level"] = self.battle_screen.player_pokemon.level
                            equipe[0]["hp"] = self.battle_screen.player_pokemon.hp
                            equipe[0]["attack"] = self.battle_screen.player_pokemon.attack
                            equipe[0]["defense"] = self.battle_screen.player_pokemon.defense
                            equipe[0]["speed"] = self.battle_screen.player_pokemon.speed
                            equipe[0]["exp"] = self.battle_screen.player_pokemon.exp
                            equipe[0]["exp_to_next"] = self.battle_screen.player_pokemon.exp_to_next
                            equipe[0]["current_hp"] = int(self.battle_screen.player_current_hp)
                            equipe[0]["moves"] = [dict(m) for m in self.battle_screen.player_moves]
                
                elif event.key == pygame.K_ESCAPE:
                    if self.battle_screen.current_menu == "moves":
                        # Retourner au menu principal
                        self.battle_screen.show_main_menu()
                    elif self.battle_screen.current_menu in ("inventory", "switch"):
                        # Empêcher l'annulation si le changement est forcé (pokémon KO)
                        if self.battle_screen.forced_switch:
                            return
                        # Annuler et revenir au menu principal de combat
                        self.battle_screen.show_main_menu()
                    elif self.battle_screen.current_menu == "release":
                        # Annuler : relâcher le Pokémon capturé
                        if self.battle_screen.captured_pending:
                            captured_name = self.battle_screen.captured_pending.get("name", "?")
                            self.battle_screen.add_to_log(f"{captured_name} a été relâché.")
                        self.battle_screen.captured_pending = None
                        victory_msgs = [f"Vous avez capturé {self.battle_screen.wild_pokemon.name} !"]
                        self.battle_screen.show_victory_messages(victory_msgs)
                        self.battle_screen.show_main_menu()
                    else:
                        # Fuir le combat
                        self.battle_screen.add_to_log("Vous avez fui le combat!")
                        self._heal_team_full()
                        self._sync_active_pokemon_state()
                        self.save_current_profile()
                        self.current_screen = "menu"
            
            elif self.current_screen == "shop":
                if event.key == pygame.K_UP:
                    self.shop_screen.move_selection_up()
                elif event.key == pygame.K_DOWN:
                    self.shop_screen.move_selection_down()
                elif event.key == pygame.K_LEFT:
                    self.shop_screen.move_selection_left()
                elif event.key == pygame.K_RIGHT:
                    self.shop_screen.move_selection_right()
                elif event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER:
                    success, message = self.shop_screen.buy_item()
                    print(f"[BOUTIQUE] {message}")
                elif event.key == pygame.K_ESCAPE:
                    self.current_screen = "menu"
            
            elif self.current_screen == "inventory":
                if event.key == pygame.K_UP:
                    if self.inventory_screen.using_ct:
                        self.inventory_screen.move_ct_selection_up()
                    else:
                        self.inventory_screen.move_selection_up()
                elif event.key == pygame.K_DOWN:
                    if self.inventory_screen.using_ct:
                        self.inventory_screen.move_ct_selection_down()
                    else:
                        self.inventory_screen.move_selection_down()
                elif event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER:
                    if self.inventory_screen.using_ct:
                        # Utiliser la CT sur le Pokémon sélectionné
                        success, message = self.inventory_screen.teach_ct_move()
                        print(f"[INVENTAIRE] {message}")
                        if success and self.inventory_screen.ct_step == "pokemon":
                            # Continue sur la sélection de capacité
                            pass
                        elif success:
                            self.inventory_screen.using_ct = False
                    else:
                        # Vérifier si on peut utiliser l'item
                        if (self.inventory_screen.inventory_items and 
                            self.inventory_screen.selected_item < len(self.inventory_screen.inventory_items)):
                            item_name = self.inventory_screen.inventory_items[self.inventory_screen.selected_item]["name"]
                            if item_name == "CT Random" or item_name.startswith("CT "):
                                success, message = self.inventory_screen.use_item()
                                print(f"[INVENTAIRE] {message}")
                            else:
                                # Vendre l'item
                                success, message = self.inventory_screen.sell_item()
                                print(f"[INVENTAIRE] {message}")
                elif event.key == pygame.K_ESCAPE:
                    if self.inventory_screen.using_ct:
                        # Annuler la sélection CT ou revenir en arrière
                        if self.inventory_screen.ct_step == "move":
                            self.inventory_screen.ct_step = "pokemon"
                        else:
                            self.inventory_screen.using_ct = False
                            self.inventory_screen.ct_step = "pokemon"
                    else:
                        self.current_screen = "menu"

    def on_loop(self):
        if self.current_screen == "intro":
            self.intro_screen.draw()
        elif self.current_screen == "starter":
            self.starter_screen.draw()
        elif self.current_screen == "menu":
            self.menu_screen.draw()
        elif self.current_screen == "team":
            self.team_screen.draw()
        elif self.current_screen == "fading_to_wild":
            self.menu_screen.draw()  # Garder le menu en arrière-plan
            self.fading_screen.update()
            self.fading_screen.draw()
            
            # Vérifier si le fondu est terminé et le chargement est complet
            if self.fading_screen.is_complete and self.pokemon_sauvage_screen.loading_complete:
                print(f"[DEBUG] Fading complete, pokemon_sauvage_screen.wild_pokemon = {self.pokemon_sauvage_screen.wild_pokemon}")
                # Passer à l'écran du Pokémon sauvage
                self.current_screen = "wild_pokemon"
        elif self.current_screen == "wild_pokemon":
            self.pokemon_sauvage_screen.draw()
        elif self.current_screen == "fading_to_battle":
            self.pokemon_sauvage_screen.draw()  # Garder l'écran en arrière-plan
            self.fading_screen.update()
            self.fading_screen.draw()
            
            # Vérifier si le fondu est terminé
            if self.fading_screen.is_complete:
                # Initialiser le combat AVANT de changer le screen
                if self.pokemon_sauvage_screen.wild_pokemon:
                    print(f"[DEBUG] Starting battle with wild_pokemon: {self.pokemon_sauvage_screen.wild_pokemon}")
                    self.battle_screen.start_battle(self.pokemon_sauvage_screen.wild_pokemon)
                else:
                    print(f"[DEBUG] ERROR: wild_pokemon is None or False! Creating fallback Pokémon...")
                    # Fallback: créer un Pokémon de secours
                    from pokemon import create_pokemon
                    fallback_pokemon = create_pokemon("Rattata", niveau=5)
                    self.pokemon_sauvage_screen.wild_pokemon = fallback_pokemon
                    self.battle_screen.start_battle(fallback_pokemon)
                # Passer à l'écran de combat
                self.current_screen = "battle"
        elif self.current_screen == "battle":
            # Mettre à jour l'animation d'attaque
            self.battle_screen.attack_animation.update()
            
            # Gérer le délai avant l'attaque de l'adversaire
            if self.battle_screen.enemy_attack_pending and self.battle_screen.enemy_attack_delay > 0:
                self.battle_screen.enemy_attack_delay -= 1
                if self.battle_screen.enemy_attack_delay == 0:
                    # Le délai est terminé, faire attaquer l'adversaire
                    if self.battle_screen.wild_current_hp > 0:
                        self.battle_screen.wild_pokemon_turn()
                        
                        # Vérifier si le Pokémon du joueur est KO
                        if self.battle_screen.player_current_hp <= 0:
                            if not self._handle_player_faint():
                                self.battle_screen.player_current_hp = 0
                                self._sync_active_pokemon_state()
                                if self.battle_screen.player_pokemon:
                                    self.battle_screen.add_to_log(f"{self.battle_screen.player_pokemon.name} est K.O.!")
                                    
                                    # Préparer les messages de défaite
                                    defeat_msgs = []
                                    defeat_msgs.append(f"{self.battle_screen.player_pokemon.name} a été vaincu par {self.battle_screen.wild_pokemon.name}...")
                                    defeat_msgs.append("Vous avez perdu le combat...")
                                
                                # Afficher les messages de défaite
                                self.battle_screen.show_victory_messages(defeat_msgs)
                        else:
                            # Retourner au menu principal après l'échange d'attaques
                            self.battle_screen.show_main_menu()
                    
                    self.battle_screen.enemy_attack_pending = False
            
            # Mettre à jour l'animation de pokéball
            self.battle_screen.update_capture_animation()
            
            # Après l'animation, gérer capture réussie ou adversaire attaque
            if not self.battle_screen.capture_animation_active and self.battle_screen.capture_animation_time > 0:
                if self.battle_screen.capture_success:
                    # Animation de capture réussie : ajouter le pokémon à l'équipe
                    self.battle_screen.add_to_log(f"{self.battle_screen.wild_pokemon.name} a été capturé !")
                    
                    # Ajouter le pokémon capturé à l'équipe si place disponible
                    if self.battle_screen.captured_pokemon and len(self.player.equipe) < 6:
                        self.player.add_pokemon(self.battle_screen.captured_pokemon)
                        self.battle_screen.add_to_log(f"{self.battle_screen.wild_pokemon.name} a été ajouté à l'équipe !")
                        self._sync_active_pokemon_state()
                        self.save_current_profile()

                        # Fin du combat après capture
                        victory_msgs = [f"Vous avez capturé {self.battle_screen.wild_pokemon.name} !"]
                        self.battle_screen.show_victory_messages(victory_msgs)
                        self.battle_screen.capture_animation_time = 0
                        return
                    elif self.battle_screen.captured_pokemon:
                        # Équipe pleine : demander quel Pokémon relâcher
                        self.battle_screen.add_to_log("Équipe pleine ! Choisissez un Pokémon à relâcher.")
                        self.battle_screen.show_release_menu(self.battle_screen.captured_pokemon)
                        self.battle_screen.capture_animation_time = 0
                        return
                else:
                    # Capture ratée : adversaire attaque maintenant
                    if self.battle_screen.wild_current_hp > 0:
                        self.battle_screen.show_main_menu()
                        self.battle_screen.wild_pokemon_turn()
                        if self.battle_screen.player_current_hp <= 0:
                            if not self._handle_player_faint():
                                self.battle_screen.player_current_hp = 0
                                self._sync_active_pokemon_state()
                                if self.battle_screen.player_pokemon:
                                    self.battle_screen.add_to_log(f"{self.battle_screen.player_pokemon.name} est K.O.!")
                                    defeat_msgs = []
                                    defeat_msgs.append(f"{self.battle_screen.player_pokemon.name} a été vaincu par {self.battle_screen.wild_pokemon.name}...")
                                    defeat_msgs.append("Vous avez perdu le combat...")
                                    self.battle_screen.show_victory_messages(defeat_msgs)
                    self.battle_screen.capture_animation_time = 0
            
            self.battle_screen.draw()
            # Afficher le pop-up si actif
            self.learn_move_screen.draw()

            if (
                self.pending_battle_key
                and not self.battle_screen.enemy_attack_pending
                and not self.battle_screen.attack_animation.is_active
                and not self.battle_screen.capture_animation_active
                and not self.battle_screen.waiting_for_input
            ):
                pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=self.pending_battle_key))
                self.pending_battle_key = None
        elif self.current_screen == "profiles":
            self.profile_screen.draw()
        elif self.current_screen == "shop":
            self.shop_screen.draw()
        elif self.current_screen == "inventory":
            self.inventory_screen.draw()
        else:
            self.nothing_screen.draw()

    def _preload_team_assets(self):
        """Précharge les images des Pokémon de l'équipe en arrière-plan."""
        if not self.player or not self.player.equipe:
            return

        def worker():
            for entry in self.player.equipe:
                try:
                    name = entry.get("name")
                    level = entry.get("level", 1)
                    overrides = {
                        "pv": entry.get("hp", 10),
                        "attaque": entry.get("attack", 5),
                        "defense": entry.get("defense", 5),
                        "vitesse": entry.get("speed", 5),
                        "exp": entry.get("exp", 0),
                    }
                    saved_exp_to_next = entry.get("exp_to_next")
                    if saved_exp_to_next is not None:
                        overrides["exp_to_next"] = saved_exp_to_next
                    p = create_pokemon(name, niveau=level, use_raw_stats=True, **overrides)
                    p._load_image()
                except Exception:
                    continue

        threading.Thread(target=worker, daemon=True).start()

    def save_current_profile(self):
        """Sauvegarde le profil actuel du joueur."""
        if self.player.profile and self.player.profile != "Default Profile":
            player_data = {
                "profile": self.player.profile,
                "money": self.player.money,
                "inventory": self.player.inventory,
                "ct_moves": self.player.ct_moves,
                "equipe": self.player.equipe,
            }
            self.save_manager.save_profile(self.player.profile, player_data)

    def on_render(self):
        window_surf = self._window_surf or pygame.display.get_surface()
        if not window_surf:
            pygame.display.flip()
            return

        win_w, win_h = window_surf.get_size()
        base_w, base_h = self.size

        scale = min(win_w / base_w, win_h / base_h)
        scaled_w = max(1, int(base_w * scale))
        scaled_h = max(1, int(base_h * scale))

        scaled_surface = pygame.transform.smoothscale(self._display_surf, (scaled_w, scaled_h))

        window_surf.fill((0, 0, 0))
        offset_x = (win_w - scaled_w) // 2
        offset_y = (win_h - scaled_h) // 2
        window_surf.blit(scaled_surface, (offset_x, offset_y))
        pygame.display.flip()

    def on_cleanup(self):
        pygame.quit()

    def on_execute(self):
        if self.on_init() == False:
            self.running = False

        while self.running:
            for event in pygame.event.get():
                self.on_event(event)
            self.on_loop()
            self.on_render()
        self.on_cleanup()

if __name__ == "__main__":
    theApp = App()
    theApp.on_execute()
