import json
import os

SYNONYM_FILE = "data/synonyms.json"

def load_synonyms():
    """Loads the learning dictionary from local storage."""
    if not os.path.exists(SYNONYM_FILE):
        os.makedirs(os.path.dirname(SYNONYM_FILE), exist_ok=True)
        with open(SYNONYM_FILE, 'w') as f:
            json.dump({}, f)
        return {}
    with open(SYNONYM_FILE, 'r') as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}

def save_synonym(foreign_trait, indian_trait):
    """Saves a new approved mapping to the learning dictionary."""
    if not foreign_trait or not indian_trait or indian_trait == "NO_MATCH":
        return
    synonyms = load_synonyms()
    # Store in lowercase for case-insensitive matching
    synonyms[foreign_trait.strip().lower()] = indian_trait.strip()
    with open(SYNONYM_FILE, 'w') as f:
        json.dump(synonyms, f, indent=4)

def check_synonym(foreign_trait):
    """Checks if a mapping already exists in memory."""
    synonyms = load_synonyms()
    return synonyms.get(foreign_trait.strip().lower(), None)