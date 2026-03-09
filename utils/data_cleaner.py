import re
import pandas as pd

def extract_valid_integer(note_val):
    if pd.isna(note_val) or note_val is None:
        return None
    note_str = str(note_val).strip()
    digits = re.findall(r'\d+', note_str)
    if digits:
        first_group = digits[0]
        if len(first_group) > 1 and first_group[0] == first_group[1]:
            return int(first_group[0])
        return int(first_group)
    return None

def get_valid_notes_list(notes_series):
    extracted = notes_series.dropna().astype(str).str.extract(r'(\d+)')[0]
    return extracted.dropna().astype(int).tolist()

def parse_indian_master_csv(csv_file):
    df = pd.read_csv(csv_file, encoding="cp1252", header=1)
    df['trait_id'] = df['Sr. No.'].notna().cumsum()
    df = df[df['trait_id'] > 0].copy()
    
    def extract_trait_name(group):
        parts = group['Characteristics'].dropna().astype(str).tolist()
        name = " ".join([p.strip() for p in parts]).strip()
        return re.sub(r'\s+', ' ', name)
    
    trait_names = df.groupby('trait_id').apply(extract_trait_name).to_dict()
    df['Full_Characteristic'] = df['trait_id'].map(trait_names)
    return df