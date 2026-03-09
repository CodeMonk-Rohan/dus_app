import pdfplumber
import pandas as pd
import requests
import json
import re
import sys

def extract_from_csv(file_path, model_name="gemma3:12b"):
    """Extract characteristics from CSV file"""
    try:
        # Try common encodings
        for encoding in ['utf-8', 'latin-1', 'cp1252']:
            try:
                df = pd.read_csv(file_path, encoding=encoding)
                print(f"[CSV Extractor] Successfully read CSV with encoding: {encoding}")
                return df
            except:
                continue
        
        print("[CSV Extractor] Failed to read CSV with any encoding")
        return pd.DataFrame(columns=["Foreign Trait", "Foreign State", "Foreign Note"])
    except Exception as e:
        print(f"[CSV Extractor] Error: {e}")
        return pd.DataFrame(columns=["Foreign Trait", "Foreign State", "Foreign Note"])

def extract_from_excel(file_path, model_name="gemma3:12b"):
    """Extract characteristics from Excel file"""
    try:
        df = pd.read_excel(file_path)
        print(f"[Excel Extractor] Successfully read Excel file with {len(df)} rows")
        return df
    except Exception as e:
        print(f"[Excel Extractor] Error: {e}")
        return pd.DataFrame(columns=["Foreign Trait", "Foreign State", "Foreign Note"])

def universal_file_extractor(file_path, file_type, model_name="gemma3:12b"):
    """
    Extracts characteristics from any supported file format.
    Tries to intelligently map columns.
    
    Returns dataframe with: Foreign Trait, Foreign State, Foreign Note
    """
    
    print(f"[Universal Extractor] Processing {file_type} file: {file_path}")
    
    # Route based on file type
    if file_type == "csv":
        df = extract_from_csv(file_path, model_name)
    elif file_type in ["xlsx", "xls"]:
        df = extract_from_excel(file_path, model_name)
    else:
        print(f"[Universal Extractor] Unsupported file type: {file_type}")
        return pd.DataFrame(columns=["Foreign Trait", "Foreign State", "Foreign Note"])
    
    if df.empty:
        return df
    
    # Try to intelligently map columns to standard format
    print(f"[Universal Extractor] Columns found: {list(df.columns)}")
    
    # Common column name patterns
    trait_patterns = ['characteristic', 'trait', 'feature', 'description', 'name']
    state_patterns = ['state', 'expression', 'level', 'value', 'description', 'rating']
    note_patterns = ['note', 'number', 'score', 'rating', 'numeric', 'code']
    
    def find_matching_column(df_cols, patterns):
        """Find column matching any pattern"""
        df_cols_lower = [str(c).lower() for c in df_cols]
        for pattern in patterns:
            for col_idx, col_name in enumerate(df_cols_lower):
                if pattern in col_name:
                    return df.columns[col_idx]
        return None
    
    # Map columns
    trait_col = find_matching_column(df.columns, trait_patterns)
    state_col = find_matching_column(df.columns, state_patterns)
    note_col = find_matching_column(df.columns, note_patterns)
    
    print(f"[Universal Extractor] Mapped columns - Trait: {trait_col}, State: {state_col}, Note: {note_col}")
    
    # Create standardized output dataframe
    result_data = []
    for idx, row in df.iterrows():
        result_data.append({
            "Foreign Trait": str(row[trait_col]).strip() if trait_col else "",
            "Foreign State": str(row[state_col]).strip() if state_col else "",
            "Foreign Note": pd.to_numeric(row[note_col], errors='coerce') if note_col else None
        })
    
    result_df = pd.DataFrame(result_data)
    print(f"[Universal Extractor] Extracted {len(result_df)} characteristics")
    
    return result_df


# Keep the original PDF extractor function for backward compatibility
from core.pdf_extractor import universal_pdf_extractor

__all__ = ['universal_file_extractor', 'universal_pdf_extractor']
