import requests
from core.synonym_engine import check_synonym

def map_trait_with_llm(foreign_trait, indian_traits_list, model_name="gemma3:12b"):
    """Checks local memory first; if unknown, asks LLM to map it."""
    
    # 1. Check Learning Engine First (Fast & 100% accurate)
    known_match = check_synonym(foreign_trait)
    if known_match and known_match in indian_traits_list:
        return known_match
        
    # 2. If unknown, fallback to LLM
    traits_formatted = "\n".join(f"- {t}" for t in indian_traits_list)
    prompt = f"""
    You are an agricultural data mapping assistant.
    Foreign Trait Name: "{foreign_trait}"
    List of standard Indian Traits:
    {traits_formatted}
    
    Which Indian trait from the list means the exact same thing as the Foreign Trait?
    Return ONLY the exact name of the Indian trait from the list. If no match is found, return "NO_MATCH".
    """
    
    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={"model": model_name, "prompt": prompt, "stream": False},
            timeout=30
        )
        result = response.json().get("response", "").strip()
        return result if result in indian_traits_list else "NO_MATCH"
    except Exception as e:
        print(f"LLM Mapping Error: {e}")
        return "LLM_ERROR"