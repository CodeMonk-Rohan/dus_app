import pdfplumber
import pandas as pd
import requests
import json
import re
import sys

def universal_pdf_extractor(pdf_file_path, model_name="gemma3:12b"):
    """
    Extracts characteristics table from DUS testing PDF.
    Returns dataframe with: Characteristic, Foreign State, Foreign Note
    """
    all_characteristics = []
    
    try:
        print(f"[PDF Extractor] Opening PDF: {pdf_file_path}")
        with pdfplumber.open(pdf_file_path) as pdf:
            print(f"[PDF Extractor] PDF has {len(pdf.pages)} pages")
            
            # Extract all text from all pages
            full_text = ""
            for page_num, page in enumerate(pdf.pages):
                print(f"[PDF Extractor] Processing page {page_num + 1}...")
                text = page.extract_text()
                if text:
                    full_text += text + "\n"
        
        if not full_text:
            print("[PDF Extractor] ERROR: No text extracted from PDF")
            return pd.DataFrame(columns=["Foreign Trait", "Foreign State", "Foreign Note"])
        
        print(f"[PDF Extractor] Total text extracted: {len(full_text)} characters")
        
        # Split into chunks for LLM processing
        chunk_size = 8000
        extracted_data_all = []
        unique_characteristics = set()  # Track duplicates
        
        print("[PDF Extractor] Testing LLM connection...")
        try:
            test_response = requests.post(
                "http://localhost:11434/api/generate",
                json={"model": model_name, "prompt": "test", "stream": False},
                timeout=6000
            )
            print(f"[PDF Extractor] LLM connection OK")
        except requests.exceptions.ConnectionError:
            print("[PDF Extractor] ERROR: Cannot connect to Ollama LLM at localhost:11434")
            return pd.DataFrame(columns=["Foreign Trait", "Foreign State", "Foreign Note"])
        
        # Process text in chunks
        for i in range(0, len(full_text), chunk_size):
            chunk_text = full_text[i:i+chunk_size]
            chunk_num = (i // chunk_size) + 1
            
            print(f"[PDF Extractor] Processing text chunk {chunk_num}...")
            
            # Improved prompt to extract characteristics with their values
            prompt = f"""Extract ONLY DUS test characteristics from the 'Characteristics observed' table.

IMPORTANT RULES:
1. Extract ONLY numbered characteristics (with Sr. No. or item number)
2. Skip headers, table instructions, footnotes, notes, or explanatory text
3. For each characteristic extract:
   - Characteristic NAME (e.g., "Tree: vigor", "Leaf blade: length")
   - STATE/DESCRIPTION observed (e.g., "medium", "small", "green")
   - NUMERIC VALUE or null

4. Ensure entries have BOTH a characteristic name AND a state/description
5. Skip incomplete or partial entries

Return ONLY valid JSON array:
[
  {{"name": "Characteristic name", "state": "State description", "value": 5}},
  {{"name": "Another characteristic", "state": "State value", "value": null}},
  ...
]

Do NOT include duplicates, headers, or any other text.

DATA:

Return ONLY a JSON array with format:
[
  {{"name": "Characteristic name", "state": "State description", "value": 5}},
  {{"name": "Another characteristic", "state": "State value", "value": null}},
  ...
]

Do NOT include headers, instructions, or any other text - ONLY the JSON array.

DATA:
{chunk_text}
"""
            
            max_retries = 3
            retry_count = 0
            chunk_extracted = False
            
            while retry_count < max_retries and not chunk_extracted:
                try:
                    print(f"[PDF Extractor] Sending chunk {chunk_num} to LLM (attempt {retry_count + 1})...")
                    
                    response = requests.post(
                        "http://localhost:11434/api/generate",
                        json={"model": model_name, "prompt": prompt, "stream": False},
                        timeout=6000
                    )
                    llm_output = response.json().get("response", "")
                    
                    # Extract JSON from response
                    json_match = re.search(r'\[.*\]', llm_output, re.DOTALL)
                    if json_match:
                        try:
                            chunk_data = json.loads(json_match.group(0))
                            if isinstance(chunk_data, list) and len(chunk_data) > 0:
                                extracted_data_all.extend(chunk_data)
                                print(f"[PDF Extractor] Chunk {chunk_num}: Successfully extracted {len(chunk_data)} characteristics")
                                chunk_extracted = True
                            else:
                                print(f"[PDF Extractor] Chunk {chunk_num}: JSON is empty or invalid format")
                                retry_count += 1
                        except json.JSONDecodeError as je:
                            print(f"[PDF Extractor] Chunk {chunk_num} JSON parse error: {je}")
                            print(f"[PDF Extractor] LLM response preview: {llm_output[:500]}...")
                            retry_count += 1
                    else:
                        print(f"[PDF Extractor] Chunk {chunk_num}: No JSON array found in response")
                        print(f"[PDF Extractor] Response preview: {llm_output[:500]}...")
                        retry_count += 1
                        
                except requests.exceptions.Timeout:
                    print(f"[PDF Extractor] Chunk {chunk_num}: LLM request timeout (600s)")
                    retry_count += 1
                except Exception as e:
                    print(f"[PDF Extractor] Chunk {chunk_num} error: {e}")
                    retry_count += 1
        
        # Deduplication and validation step
        deduplicated_data = []
        seen_characteristics = {}
        
        for item in extracted_data_all:
            # Validate that we have required fields
            name = item.get("name", "").strip() if item.get("name") else None
            state = item.get("state", "").strip() if item.get("state") else None
            value = item.get("value")
            
            # Skip invalid entries (missing name or state)
            if not name or not state:
                print(f"[PDF Extractor] Skipping invalid entry: {item}")
                continue
            
            # Normalize characteristic name for deduplication
            name_lower = name.lower()
            
            # Check for duplicates - if we've seen this characteristic, skip it
            if name_lower in seen_characteristics:
                print(f"[PDF Extractor] Skipping duplicate: {name}")
                continue
            
            seen_characteristics[name_lower] = True
            deduplicated_data.append({
                "name": name,
                "state": state,
                "value": value
            })
        
        # Convert extracted data to dataframe format expected by app
        if deduplicated_data:
            print(f"[PDF Extractor] After deduplication: {len(deduplicated_data)} unique characteristics")
            
            # Transform to format used by mapping engine
            df_result = pd.DataFrame([
                {
                    "Foreign Trait": item.get("name", ""),
                    "Foreign State": item.get("state", ""),
                    "Foreign Note": item.get("value", None)
                }
                for item in deduplicated_data
            ])
            
            print(f"[PDF Extractor] Final dataframe: {len(df_result)} rows")
            return df_result
        else:
            print("[PDF Extractor] ERROR: No valid characteristics extracted after deduplication")
            return pd.DataFrame(columns=["Foreign Trait", "Foreign State", "Foreign Note"])
            
    except Exception as e:
        print(f"[PDF Extractor] Critical extraction error: {e}")
        import traceback
        traceback.print_exc()
        return pd.DataFrame(columns=["Foreign Trait", "Foreign State", "Foreign Note"])