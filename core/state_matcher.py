from fuzzywuzzy import fuzz
from fuzzywuzzy import process
import re

def detect_intermediate_state(state_text):
    """
    Detect if a state is an intermediate/composite state (e.g., 'medium to strong')
    Returns: (is_intermediate, flag_message)
    """
    if not state_text or pd.isna(state_text):
        return False, None
    
    state_lower = str(state_text).lower().strip()
    
    # Keywords that indicate intermediate states
    composite_keywords = [
        ' to ',
        ' and ',
        ' or ',
        'intermediate',
        'range',
        'between',
        '-'
    ]
    
    for keyword in composite_keywords:
        if keyword in state_lower:
            return True, f"Intermediate state detected: '{state_text}' contains range or composite description"
    
    return False, None

def fuzzy_match_state(input_state, valid_states, threshold=75):
    """
    Find best matching state using fuzzy matching.
    Returns: (matched_state, confidence_score, alternative_matches)
    """
    if not input_state or not valid_states:
        return None, 0, []
    
    input_state_str = str(input_state).lower().strip()
    
    # Extract just the state names (remove numeric ranges in parentheses)
    clean_states = {}
    for state in valid_states:
        state_str = str(state).lower().strip()
        # Remove ranges like "(4.0-7.0)" from state names
        clean_state = re.sub(r'\s*\([^)]*\)\s*', '', state_str).strip()
        clean_states[state] = clean_state
    
    # Try exact match first
    for original, clean in clean_states.items():
        if input_state_str == clean or input_state_str == str(original).lower():
            return original, 100, []
    
    # Try substring match (high confidence)
    for original, clean in clean_states.items():
        if clean in input_state_str or input_state_str in clean:
            confidence = 90
            return original, confidence, []
    
    # Try fuzzy matching
    best_match = process.extractBests(
        input_state_str,
        clean_states.values(),
        scorer=fuzz.token_set_ratio,
        score_cutoff=threshold,
        limit=3
    )
    
    if best_match:
        # Find original state name for the best match
        best_clean = best_match[0][0]
        matched_original = [k for k, v in clean_states.items() if v == best_clean][0]
        confidence = best_match[0][1]
        
        # Get alternatives
        alternatives = [(str(orig), score) for orig, score in best_match[1:]]
        
        return matched_original, confidence, alternatives
    
    return None, 0, []

def match_state_with_fuzzy(input_state, trait_rules, threshold=75):
    """
    Match input state to valid Indian states using fuzzy matching.
    trait_rules = {"weak": 3, "medium": 5, "strong": 7}
    
    Returns: (matched_state, indian_note, confidence, is_fuzzy, flag_message)
    """
    if not input_state:
        return None, None, 0, False, "No state provided"
    
    input_state_str = str(input_state).strip()
    valid_states = list(trait_rules.keys())
    
    # Check for intermediate state first
    is_intermediate, intermediate_msg = detect_intermediate_state(input_state_str)
    if is_intermediate:
        return None, None, 0, False, intermediate_msg
    
    # Try fuzzy matching
    matched_state, confidence, alternatives = fuzzy_match_state(
        input_state_str,
        valid_states,
        threshold=threshold
    )
    
    if matched_state:
        indian_note = trait_rules[matched_state]
        is_fuzzy = confidence < 100  # Mark as fuzzy if not 100% match
        
        if is_fuzzy:
            alt_text = ""
            if alternatives:
                alt_text = f" (Alternatives: {', '.join([f'{s[0]} ({int(s[1])}%)' for s in alternatives[:2]])})"
            flag_msg = f"Fuzzy match: '{input_state_str}' → '{matched_state}' ({int(confidence)}% confidence){alt_text}"
        else:
            flag_msg = f"Exact match: '{matched_state}' → {indian_note}"
        
        return matched_state, indian_note, confidence, is_fuzzy, flag_msg
    
    return None, None, 0, False, f"No match found for state: '{input_state_str}'"


import pandas as pd
