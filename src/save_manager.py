import json
import os
from pathlib import Path
from paths import SAVES_DIR


class SaveManager:
    
    SAVE_DIR = str(SAVES_DIR)
    PROFILE_EXTENSION = ".json"
    
    def __init__(self):
        # Créer le dossier de sauvegarde s'il n'existe pas
        if not os.path.exists(self.SAVE_DIR):
            os.makedirs(self.SAVE_DIR)
    
    def get_profile_path(self, profile_name):
        return os.path.join(self.SAVE_DIR, f"{profile_name}{self.PROFILE_EXTENSION}")
    
    def list_profiles(self):
        profiles = []
        if os.path.exists(self.SAVE_DIR):
            for file in os.listdir(self.SAVE_DIR):
                if file.endswith(self.PROFILE_EXTENSION):
                    profile_name = file[:-len(self.PROFILE_EXTENSION)]
                    profiles.append(profile_name)
        return sorted(profiles)
    
    def profile_exists(self, profile_name):
        return os.path.exists(self.get_profile_path(profile_name))
    
    def save_profile(self, profile_name, player_data):
        try:
            path = self.get_profile_path(profile_name)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(player_data, f, ensure_ascii=False, indent=2)
            return True, f"Profil '{profile_name}' sauvegardé avec succès !"
        except Exception as e:
            return False, f"Erreur lors de la sauvegarde : {str(e)}"
    
    def load_profile(self, profile_name):
        try:
            path = self.get_profile_path(profile_name)
            if not os.path.exists(path):
                return False, f"Profil '{profile_name}' non trouvé"
            
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return True, data
        except Exception as e:
            return False, f"Erreur lors du chargement : {str(e)}"
    
    def delete_profile(self, profile_name):
        try:
            path = self.get_profile_path(profile_name)
            if not os.path.exists(path):
                return False, f"Profil '{profile_name}' non trouvé"
            
            os.remove(path)
            return True, f"Profil '{profile_name}' supprimé avec succès"
        except Exception as e:
            return False, f"Erreur lors de la suppression : {str(e)}"
    
    def get_profile_info(self, profile_name):
        success, data = self.load_profile(profile_name)
        if not success:
            return None
        
        info = {
            "profile": profile_name,
            "money": data.get("money", 0),
            "team_size": len(data.get("equipe", [])),
        }
        
        if data.get("equipe"):
            first_pokemon = data["equipe"][0]
            info["first_pokemon"] = first_pokemon.get("name", "?")
            info["first_level"] = first_pokemon.get("level", 1)
        
        return info
