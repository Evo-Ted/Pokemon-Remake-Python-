import os
from pathlib import Path
from pokemon import Pokemon
import requests
import json
import pyperclip
from paths import CACHE_DIR, DATA_DIR

# Cache local pour éviter de re-taper l'API en boucle
_POKEAPI_CACHE = {}

# Cache local disque pour les détails des attaques
_MOVE_DETAILS_CACHE = {}
_MOVE_CACHE_LOADED = False
_MOVE_CACHE_PATH = CACHE_DIR / "move_details_cache.json"

# Mapping des types (EN -> FR)
_TYPE_EN_TO_FR = {
    "normal": "Normal",
    "fire": "Feu",
    "water": "Eau",
    "electric": "Electrik",
    "grass": "Plante",
    "ice": "Glace",
    "fighting": "Combat",
    "poison": "Poison",
    "ground": "Sol",
    "flying": "Vol",
    "psychic": "Psy",
    "bug": "Insecte",
    "rock": "Roche",
    "ghost": "Spectre",
    "dragon": "Dragon",
    "dark": "Ténèbres",
    "steel": "Acier",
    "fairy": "Fée",
}

def _fetch_pokeapi_stats_types(pokemon_id):
    """Récupère les stats et types officiels depuis PokeAPI (avec cache)."""
    if pokemon_id in _POKEAPI_CACHE:
        return _POKEAPI_CACHE[pokemon_id]

    pokemon_url = f"https://pokeapi.co/api/v2/pokemon/{pokemon_id}/"

    try:
        resp = requests.get(pokemon_url, timeout=10)
        resp.raise_for_status()

        data = resp.json()

        stats_map = {s["stat"]["name"]: s["base_stat"] for s in data.get("stats", [])}
        types_list = sorted(data.get("types", []), key=lambda t: t.get("slot", 0))
        types_fr = [
            _TYPE_EN_TO_FR.get(t["type"]["name"], t["type"]["name"].capitalize())
            for t in types_list
        ]

        # Moyennes entre attaque physique et spéciale, défense physique et spéciale
        attack = stats_map.get("attack", 0)
        special_attack = stats_map.get("special-attack", 0)
        attaque = int((attack + special_attack) / 2) if attack and special_attack else (attack or special_attack)

        defense = stats_map.get("defense", 0)
        special_defense = stats_map.get("special-defense", 0)
        defense_stat = int((defense + special_defense) / 2) if defense and special_defense else (defense or special_defense)

        image_path = data['sprites']['other']['official-artwork']['front_default']
        
        result = {
            "pv": stats_map.get("hp"),
            "attaque": attaque,
            "defense": defense_stat,
            "vitesse": stats_map.get("speed"),
            "types": types_fr,
            "image_path": image_path,
        }
        _POKEAPI_CACHE[pokemon_id] = result
        return result
    except requests.RequestException as exc:
        print(f"[WARN] PokeAPI indisponible pour l'ID {pokemon_id}: {exc}")
        _POKEAPI_CACHE[pokemon_id] = None
        return None

def generate_pokemon_data_json():
    """Génère pokemon_data.json en récupérant les stats/types/images depuis l'API."""
    # Dictionnaire minimal : nom -> {id, niveau évolution}
    base_pokemon = {
        "Vipélierre": {"id": 495, "evo": 1},
        "Lianaja": {"id": 496, "evo": 16},
        "Majaspic": {"id": 497, "evo": 36},
        "Tiplouf": {"id": 393, "evo": 1},
        "Prinplouf": {"id": 394, "evo": 16},
        "Pingoléon": {"id": 395, "evo": 36},
        "Feunnec": {"id": 653, "evo": 1},
        "Roussil": {"id": 654, "evo": 16},
        "Goupelin": {"id": 655, "evo": 36},
        "Chenipan": {"id": 10, "evo": 1},
        "Chrysacier": {"id": 11, "evo": 7},
        "Papilusion": {"id": 12, "evo": 10},
        "Rattata": {"id": 19, "evo": 1},
        "Rattatac": {"id": 20, "evo": 20},
        "Pichu": {"id": 172, "evo": 1},
        "Pikachu": {"id": 25, "evo": 10},
        "Raichu": {"id": 26, "evo": 26},
        "Nirondelle": {"id": 276, "evo": 1},
        "Hélédelle": {"id": 277, "evo": 20},
        "Tarsal": {"id": 280, "evo": 1},
        "Kirlia": {"id": 281, "evo": 20},
        "Gardevoir": {"id": 282, "evo": 30},
        "Teddiursa": {"id": 216, "evo": 1},
        "Ursaring": {"id": 217, "evo": 30},
        "Magicarpe": {"id": 129, "evo": 1},
        "Léviator": {"id": 130, "evo": 20},
        "Draby": {"id": 371, "evo": 1},
        "Drackhaus": {"id": 372, "evo": 30},
        "Drattak": {"id": 373, "evo": 55},
        "Terhal": {"id": 374, "evo": 1},
        "Métang": {"id": 375, "evo": 20},
        "Métalosse": {"id": 376, "evo": 45},
        "Etourmi": {"id": 396, "evo": 1},
        "Etourvol": {"id": 397, "evo": 20},
        "Etouraptor": {"id": 398, "evo": 40},
        "Riolu": {"id": 447, "evo": 1},
        "Lucario": {"id": 448, "evo": 30},
        "Mascaïman": {"id": 551, "evo": 1},
        "Escroco": {"id": 552, "evo": 24},
        "Crocorible": {"id": 553, "evo": 40},
        "Baggiguane": {"id": 559, "evo": 1},
        "Baggaïd": {"id": 560, "evo": 30},
        "Nucléos": {"id": 577, "evo": 1},
        "Méios": {"id": 578, "evo": 30},
        "Symbios": {"id": 579, "evo": 60},
        "Polarhume": {"id": 613, "evo": 1},
        "Polagriffe": {"id": 614, "evo": 30},
        "Venalgue": {"id": 690, "evo": 1},
        "Kravarech": {"id": 691, "evo": 30},
        "Rocabot": {"id": 744, "evo": 1},
        "Lougaroc": {"id": 745, "evo": 25},
        "Tritox": {"id": 757, "evo": 1},
        "Malamandre": {"id": 758, "evo": 30},
        "Mimiqui": {"id": 778, "evo": 1},
        "Griknot": {"id": 443, "evo": 1},
        "Carmache": {"id": 444, "evo": 35},
        "Carchacrok": {"id": 445, "evo": 50},
        "Charbambin": {"id": 935, "evo": 1},
        "Carmadura": {"id": 936, "evo": 24},
        "Mimantis": {"id": 753, "evo": 1},
        "Floramantis": {"id": 754, "evo": 35},
        "Frissonille": {"id": 872, "evo": 1},
        "Beldeneige": {"id": 873, "evo": 30},
        "Fantominus": {"id": 92, "evo": 1},
        "Spectrum": {"id": 93, "evo": 25},
        "Ectoplasma": {"id": 94, "evo": 45},
        "Baudrive": {"id": 425, "evo": 1},
        "Grodrive": {"id": 426, "evo": 30},
        "Axoloto": {"id": 194, "evo": 1},
        "Terraiste": {"id": 980, "evo": 30},
        "Ptyranidur": {"id": 696, "evo": 1},
        "Rexillius": {"id": 697, "evo": 30},
        "Evoli": {"id": 133, "evo": 1},
        "Noctali": {"id": 197, "evo": 20},
        "Zorua": {"id": 570, "evo": 1},
        "Zoroark": {"id": 571, "evo": 30},
        "Taupiqueur": {"id": 50, "evo": 1},
        "Triopikeur": {"id": 51, "evo": 20},
        "Machoc": {"id": 66, "evo": 1},
        "Machopeur": {"id": 67, "evo": 28},
        "Mackogneur": {"id": 68, "evo": 40},
        "Minisange": {"id": 821, "evo": 1},
        "Bleuseille": {"id": 822, "evo": 25},
        "Corvaillus": {"id": 823, "evo": 45},
        "Monorpale": {"id": 679, "evo": 1},
        "Dimoclès": {"id": 680, "evo": 35},
        "Exagide": {"id": 681, "evo": 45},
        "Lixy": {"id": 403, "evo": 1},
        "Luxio": {"id": 404, "evo": 15},
        "Luxray": {"id": 405, "evo": 30},
        "Larveyette": {"id": 540, "evo": 1},
        "Couverdure": {"id": 541, "evo": 20},
        "Manternel": {"id": 542, "evo": 40},
        "Scalpion": {"id": 624, "evo": 1},
        "Scalproie": {"id": 625, "evo": 30},
        "Arceus": {"id": 493, "evo": 1},
        "Shaymin": {"id": 492, "evo": 1},
        "Kyogre": {"id": 382, "evo": 1},
        "Reshiram": {"id": 643, "evo": 1},
        "Zekrom": {"id": 644, "evo": 1},
        "Koraidon": {"id": 1007, "evo": 1},
        "Mewtwo": {"id": 150, "evo": 1},
        "Genesect": {"id": 649, "evo": 1},
        "Diancie": {"id": 719, "evo": 1},
        "Groudon": {"id": 383, "evo": 1},
        "Giratina": {"id": 487, "evo": 1},
        "Artikodin": {"id": 144, "evo": 1},
        "Dialga": {"id": 483, "evo": 1},
        "Zygarde": {"id": 718, "evo": 1},
        "Yveltal": {"id": 717, "evo": 1},
        "Xerneas": {"id": 716, "evo": 1},
    }
    
    result = {}
    total = len(base_pokemon)
    
    print(f"Génération de pokemon_data.json ({total} Pokémon)...")
    print("Récupération des données depuis PokeAPI...\n")
    
    for i, (name, data) in enumerate(base_pokemon.items(), 1):
        pokemon_id = data["id"]
        print(f"[{i}/{total}] {name} (ID: {pokemon_id})...", end="", flush=True)
        
        api_data = _fetch_pokeapi_stats_types(pokemon_id)
        
        if api_data:
            result[name] = {
                "id": pokemon_id,
                "pv": api_data["pv"],
                "attaque": api_data["attaque"],
                "defense": api_data["defense"],
                "vitesse": api_data["vitesse"],
                "type": api_data["types"],
                "image_path": api_data["image_path"],
                "evolutionStageRequired": data["evo"],
            }
            print(" ✓")
        else:
            result[name] = {
                "id": pokemon_id,
                "pv": 50,
                "attaque": 50,
                "defense": 50,
                "vitesse": 50,
                "type": ["Normal"],
                "image_path": "",
                "evolutionStageRequired": data["evo"],
            }
            print(" ✗ (données par défaut)")
    
    output_file = DATA_DIR / "pokemon_data.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ pokemon_data.json généré avec {len(result)} Pokémon")
    print(f"Fichier sauvegardé : {output_file}")
    
    return result

# Chargement du pokédex depuis le fichier JSON
def _load_pokemon_data():
    """Charge les données Pokémon depuis pokemon_data.json."""
    if not (DATA_DIR / "pokemon_data.json").exists():
        raise FileNotFoundError(
            "pokemon_data.json introuvable. Exécutez generate_pokemon_data_json() pour le créer."
        )
    
    try:
        with open(DATA_DIR / "pokemon_data.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        raise RuntimeError(f"Erreur lors du chargement de pokemon_data.json: {e}")

# Dictionnaire des fiches espèces chargé depuis JSON
POKEMON_DATA = _load_pokemon_data()

def create_pokemon(nom, niveau, **overrides):
    """Retourne une instance de Pokemon à partir du nom, avec overrides possibles (niveau, pv, etc.)."""
    use_raw_stats = overrides.pop("use_raw_stats", False)
    base = POKEMON_DATA[nom].copy()
    base.update(overrides)

    # Calculer des stats adaptées au niveau (formule équilibrée)
    def calc_hp(base_hp, level):
        # Formule Pokémon simplifiée pour HP
        return max(10, int(((2 * base_hp + 10) * level) / 100 + level + 10))

    def calc_stat(base_stat, level):
        # Formule Pokémon simplifiée pour autres stats (sans réduction)
        return max(5, int((((2 * base_stat + 5) * level) / 100 + 5)))

    if use_raw_stats:
        hp = base["pv"]
        attack = base["attaque"]
        defense = base["defense"]
        speed = base["vitesse"]
    else:
        hp = calc_hp(base["pv"], niveau)
        attack = calc_stat(base["attaque"], niveau)
        defense = calc_stat(base["defense"], niveau)
        speed = calc_stat(base["vitesse"], niveau)
    
    # Conserver les stats de base pour la croissance
    base_stats = {
        "hp": base["pv"],
        "attack": base["attaque"],
        "defense": base["defense"],
        "speed": base["vitesse"]
    }

    p = Pokemon(
        nom,
        base["id"],
        niveau,
        base["type"],
        hp,
        attack,
        defense,
        speed,
        base["image_path"],
        base.get("evolutionStageRequired", 1),
        base_stats,
    )

    # Appliquer éventuellement l'XP persistée
    if "exp" in overrides:
        p.exp = overrides["exp"]
    if "exp_to_next" in overrides:
        p.exp_to_next = overrides["exp_to_next"]

    return p

def get_evolution(current_species, current_level, trigger='level'):
    """Retourne le nom de l'évolution si le Pokémon peut évoluer à ce niveau, sinon None.
    
    Args:
        current_species: Nom de l'espèce actuelle
        current_level: Niveau actuel du Pokémon
    
    Returns:
        str ou None: Le nom de l'évolution ou None
    """
    # N'autoriser l'évolution que si le déclencheur est une montée de niveau
    if trigger != 'level':
        return None
    # Cas spécial : Charbambin -> Carmadura (niveau requis)
    if current_species == "Charbambin":
        if current_level >= POKEMON_DATA.get("Carmadura", {}).get("evolutionStageRequired", 24):
            return "Carmadura"

    # Chercher toutes les espèces qui peuvent évoluer à partir de l'espèce actuelle
    for species_name, data in POKEMON_DATA.items():
        # L'évolution doit avoir le même type de base et un niveau d'évolution requis
        if species_name != current_species and data.get("evolutionStageRequired"):
            # Empêcher Carmadura d'être proposée par une autre espèce
            if species_name == "Carmadura" and current_species != "Charbambin":
                continue
            # Vérifier si c'est l'évolution suivante logique
            current_data = POKEMON_DATA.get(current_species, {})
            current_stage = current_data.get("evolutionStageRequired", 1)
            next_stage = data.get("evolutionStageRequired")
            
            # Vérifier que les types correspondent (au moins un type en commun)
            current_types = current_data.get("type", [])
            next_types = data.get("type", [])
            has_common_type = any(t in next_types for t in current_types)
            
            # C'est une évolution si :
            # - Le stage d'évolution est juste après
            # - Le niveau requis est atteint ou dépassé
            # - Les types correspondent
            if (has_common_type and 
                next_stage > current_stage and 
                current_level >= next_stage):
                # Trouver l'évolution la plus proche (pas un stade trop avancé)
                return species_name
    
    return None

def list_species():
    """Liste des noms d'espèces disponibles."""
    return list(POKEMON_DATA.keys())

def get_image_url(pokemon_id):
    r = requests.get(f"https://pokeapi.co/api/v2/pokemon/{pokemon_id}/")
    data = json.loads(r.content)
    image_url = data['sprites']['other']['official-artwork']['front_default']
    print(f"{pokemon_id}: {image_url}")
    return image_url

def load_all_pokemon_moves():
    """Charge toutes les capacités des Pokémons du dictionnaire et les sauvegarde dans un fichier JSON."""
    all_moves = {}
    
    print("Chargement des capacités de tous les Pokémons...")
    print(f"Total de Pokémons à traiter : {len(POKEMON_DATA)}")
    
    for i, (pokemon_name, pokemon_data) in enumerate(POKEMON_DATA.items(), 1):
        pokemon_id = pokemon_data["id"]
        print(f"[{i}/{len(POKEMON_DATA)}] Chargement de {pokemon_name} (ID: {pokemon_id})...")
        
        try:
            # Récupérer les données du Pokémon depuis l'API
            r = requests.get(f"https://pokeapi.co/api/v2/pokemon/{pokemon_id}/", timeout=10)
            r.raise_for_status()
            data = r.json()
            
            # Extraire les capacités
            moves_list = []
            for move_data in data.get("moves", []):
                move_name = move_data["move"]["name"]
                
                # Récupérer le niveau d'apprentissage (prendre la première version disponible)
                level_learned = 0
                if move_data.get("version_group_details"):
                    level_learned = move_data["version_group_details"][0].get("level_learned_at", 0)
                
                moves_list.append({
                    "name": move_name,
                    "level": level_learned
                })
            
            # Trier par niveau d'apprentissage
            moves_list.sort(key=lambda x: x["level"])
            
            all_moves[pokemon_name] = {
                "id": pokemon_id,
                "moves": moves_list
            }
            
            print(f"   ✓ {len(moves_list)} capacités chargées")
            
        except Exception as e:
            print(f"   ✗ Erreur : {e}")
            all_moves[pokemon_name] = {
                "id": pokemon_id,
                "moves": []
            }
    
    # Sauvegarder dans un fichier JSON
    output_file = DATA_DIR / "pokemon_moves.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(all_moves, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Capacités sauvegardées dans {output_file}")
    print(f"Total de Pokémons traités : {len(all_moves)}")
    
    return all_moves

def get_pokemon_moves(pokemon_name):
    """Récupère les capacités d'un Pokémon depuis le fichier JSON."""
    try:
        with open(DATA_DIR / "pokemon_moves.json", "r", encoding="utf-8") as f:
            all_moves = json.load(f)
        return all_moves.get(pokemon_name, {}).get("moves", [])
    except FileNotFoundError:
        print("Le fichier pokemon_moves.json n'existe pas. Utilisez load_all_pokemon_moves() pour le créer.")
        return []

# Cache pour les détails des attaques

def _load_move_cache_once():
    global _MOVE_CACHE_LOADED
    if _MOVE_CACHE_LOADED:
        return
    _MOVE_CACHE_LOADED = True
    if _MOVE_CACHE_PATH.exists():
        try:
            with open(_MOVE_CACHE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    _MOVE_DETAILS_CACHE.update(data)
        except Exception as exc:
            print(f"[WARN] Cache attaques illisible: {exc}")


def _save_move_cache():
    try:
        _MOVE_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(_MOVE_CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(_MOVE_DETAILS_CACHE, f, ensure_ascii=False, indent=2)
    except Exception as exc:
        print(f"[WARN] Cache attaques non sauvegardé: {exc}")


def get_move_details(move_name):
    """Récupère les détails d'une attaque depuis l'API (nom français, type, catégorie, effets)."""
    _load_move_cache_once()
    # Vérifier le cache d'abord
    if move_name in _MOVE_DETAILS_CACHE:
        return _MOVE_DETAILS_CACHE[move_name]
    
    try:
        # Récupérer les données de l'attaque depuis PokeAPI
        response = requests.get(f"https://pokeapi.co/api/v2/move/{move_name}/", timeout=10)
        if response.status_code != 200:
            fallback = {"name_fr": move_name.replace("-", " ").title(), "type": "Normal", "damage_class": "physical", "stat_changes": [], "heal_percent": 0}
            _MOVE_DETAILS_CACHE[move_name] = fallback
            _save_move_cache()
            return fallback
        
        data = response.json()
        
        # Récupérer le nom français
        name_fr = move_name.replace("-", " ").title()  # Défaut
        for name_entry in data.get("names", []):
            if name_entry.get("language", {}).get("name") == "fr":
                name_fr = name_entry.get("name", name_fr)
                break
        
        # Récupérer le type et le convertir en français
        type_en = data.get("type", {}).get("name", "normal")
        type_map = {
            "grass": "Plante", "fire": "Feu", "water": "Eau",
            "electric": "Electrik", "psychic": "Psy", "ice": "Glace",
            "dragon": "Dragon", "dark": "Ténèbres", "fairy": "Fée",
            "normal": "Normal", "fighting": "Combat", "flying": "Vol",
            "poison": "Poison", "ground": "Sol", "rock": "Roche",
            "bug": "Insecte", "ghost": "Spectre", "steel": "Acier"
        }
        type_fr = type_map.get(type_en, "Normal")
        
        # Récupérer la catégorie de dégâts (physical, special, status)
        damage_class = data.get("damage_class", {}).get("name", "physical")
        
        # Récupérer les changements de stats
        stat_changes = data.get("stat_changes", [])
        
        # Détecter le soin (heal)
        heal_percent = 0
        if data.get("meta", {}).get("drain") and data.get("meta", {}).get("drain") > 0:
            heal_percent = data.get("meta", {}).get("drain")
        elif "heal" in move_name or "recover" in move_name or "synthesis" in move_name or "roost" in move_name:
            heal_percent = 50  # Par défaut 50% pour les moves de soin
        
        # Mettre en cache
        move_details = {
            "name_fr": name_fr,
            "type": type_fr,
            "damage_class": damage_class,
            "stat_changes": stat_changes,
            "heal_percent": heal_percent
        }
        _MOVE_DETAILS_CACHE[move_name] = move_details
        _save_move_cache()
        return move_details
        
    except Exception:
        # En cas d'erreur, retourner des valeurs par défaut
        fallback = {"name_fr": move_name.replace("-", " ").title(), "type": "Normal", "damage_class": "physical", "stat_changes": [], "heal_percent": 0}
        _MOVE_DETAILS_CACHE[move_name] = fallback
        _save_move_cache()
        return fallback

def get_pokemon_moves_by_level(pokemon_name, max_level):
    """Récupère les capacités qu'un Pokémon peut apprendre jusqu'à un certain niveau avec détails."""
    all_moves = get_pokemon_moves(pokemon_name)
    # Filtrer les capacités apprises par niveau (exclure les CT pour l'instant)
    available_moves = []
    for move in all_moves:
        if 0 < move["level"] <= max_level:
            # Récupérer les détails de l'attaque
            details = get_move_details(move["name"])
            available_moves.append({
                "name": move["name"],
                "name_fr": details["name_fr"],
                "type": details["type"],
                "damage_class": details["damage_class"],
                "stat_changes": details["stat_changes"],
                "heal_percent": details["heal_percent"],
                "level": move["level"]
            })
    return available_moves

def moves_pokemon(pokemon_id):
    """Fonction legacy - préférer get_pokemon_moves()"""
    r = requests.get(f"https://pokeapi.co/api/v2/pokemon/{pokemon_id}/")
    data = json.loads(r.content)
    moves = [move['move']['name'] for move in data['moves']]
    return moves