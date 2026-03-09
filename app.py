import streamlit as st
import pandas as pd
import io
import os
import json
import glob

from core.pdf_extractor import universal_pdf_extractor
from core.llm_mapper import map_trait_with_llm
from core.synonym_engine import save_synonym
from utils.data_cleaner import extract_valid_integer

# --- Professional Page Configuration ---
st.set_page_config(
    page_title="DUS Converter Pro",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={"About": "Convert DUS testing data from any Region to Indian Standards"}
)

# --- Custom CSS for Professional Styling ---
st.markdown("""
<style>
    /* Main container styling */
    .main {
        padding: 2rem 2rem;
    }
    
    
    .header-title h1 {
        margin: 0;
        font-size: 2.5em;
        font-weight: 700;
    }
    
    .header-subtitle {
        color: rgba(255, 255, 255, 0.9);
        margin-top: 0.5rem;
        font-size: 1.1em;
    }
    
    /* Card styling */
    .metric-card {
        background: white;
        border-radius: 8px;
        padding: 1.5rem;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.08);
        border-left: 4px solid #667eea;
    }
    
    /* Section divider */
    .section-header {
        color: #333;
        font-size: 1.3em;
        font-weight: 600;
        margin-top: 2rem;
        margin-bottom: 1rem;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid #667eea;
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 6px;
        padding: 0.75rem 1.5rem;
        font-weight: 600;
        box-shadow: 0 4px 8px rgba(102, 126, 234, 0.3);
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 12px rgba(102, 126, 234, 0.4);
    }
    
    /* Input styling */
    .stSelectbox, .stFileUploader {
        border-radius: 6px;
    }
    
    /* Data editor styling */
    .stDataEditor {
        border-radius: 8px;
        border: 1px solid #e0e0e0;
    }
    
    /* Status indicators */
    .status-success {
        background: #d4edda;
        color: #155724;
        padding: 1rem;
        border-radius: 6px;
        border-left: 4px solid #28a745;
    }
    
    .status-warning {
        background: #fff3cd;
        color: #856404;
        padding: 1rem;
        border-radius: 6px;
        border-left: 4px solid #ffc107;
    }
    
    .status-error {
        background: #f8d7da;
        color: #721c24;
        padding: 1rem;
        border-radius: 6px;
        border-left: 4px solid #dc3545;
    }
</style>
""", unsafe_allow_html=True)

# --- Professional Header ---
st.markdown("""
<div class="header-title">
    <h1>DUS Converter</h1>
</div>
""", unsafe_allow_html=True)

# --- Initialize Session State for Model ---
if 'selected_model' not in st.session_state:
    st.session_state.selected_model = "gemma3:12b"

# --- Professional Sidebar ---
st.sidebar.markdown("### Configuration")
st.sidebar.divider()

# Check if Ollama is running
import requests as req_check
try:
    req_check.get("http://localhost:11434", timeout=5)
    ollama_status = "Online"
    ollama_color = "green"
except:
    ollama_status = "Offline"
    ollama_color = "red"

# Display Ollama status with better styling
col1, col2 = st.sidebar.columns([1, 1])
with col1:
    st.markdown(f"**Ollama Status**: {ollama_status}")

if "Offline" in ollama_status:
    st.sidebar.warning("⚠️ Start Ollama with: `ollama serve`")

st.sidebar.divider()

# LLM Model Selection
st.sidebar.markdown("**LLM Model Selection**")
st.session_state.selected_model = st.sidebar.text_input(
    "Model Name",
    value=st.session_state.selected_model,
    placeholder="e.g., gemma3:12b, llama3:8b, mistral, neural-chat",
    help="Enter any Ollama model name. Run 'ollama list' to see available models"
)
st.sidebar.caption(f"Current: `{st.session_state.selected_model}`")

st.sidebar.divider()


# --- Ensure Directories Exist ---
os.makedirs("data/client_uploads", exist_ok=True)
os.makedirs("data/final_exports", exist_ok=True)
os.makedirs("templates", exist_ok=True)

# --- Session State Management ---
if 'processed_data' not in st.session_state:
    st.session_state.processed_data = None

def reset_state():
    """Clears the saved data if the user selects a new crop or uploads a new file."""
    st.session_state.processed_data = None

# --- Dynamic Crop Detection ---
# Scans the templates folder and finds all JSON rulebooks automatically
available_jsons = glob.glob("templates/*.json")

# Create a dictionary mapping the clean UI name to the actual file path
# Example: {"Apples": "templates/apples.json"}
crop_options_dict = {os.path.basename(f).replace(".json", "").capitalize(): f for f in available_jsons}

if not crop_options_dict:
    st.warning("⚠️ No crop templates found! Please add your JSON files (e.g., apples.json) to the 'templates' folder.")
    st.stop()

if not crop_options_dict:
    st.warning("⚠️ No crop templates found! Please add your JSON files (e.g., apples.json) to the 'templates' folder.")
    st.stop()

# --- Input Section with Professional Styling ---
st.markdown("<div class='section-header'> Select Standard & Upload Data</div>", unsafe_allow_html=True)

col1, col2 = st.columns([1, 2], gap="large")

with col1:
    st.markdown("**Select Crop Standard**")
    crop_choice_label = st.selectbox(
        "Crop",
        list(crop_options_dict.keys()),
        on_change=reset_state,
        label_visibility="collapsed"
    )
    st.caption(f"Using: `{crop_choice_label}` standard")

with col2: 
    st.markdown("**Upload Variety Data**")
    client_file = st.file_uploader(
        "File",
        type=['pdf', 'csv', 'xlsx', 'xls', 'txt'],
        on_change=reset_state,
        label_visibility="collapsed",
        help="PDF, CSV, Excel, or TXT files with characteristics data"
    )
    if client_file:
        st.caption(f"File: `{client_file.name}` • Size: {client_file.size/1024:.1f} KB")

# --- Processing Pipeline ---
if client_file:
    process_col1, process_col2, process_col3 = st.columns([2, 1, 2])
    
    with process_col2:
        process_button = st.button("Start Processing", type="primary", use_container_width=True)
    
    if process_button:
        st.markdown("<div class='status-success'>Processing started...</div>", unsafe_allow_html=True)
        
        # 1. Load the Auto-Selected JSON Rulebook
        json_path = crop_options_dict[crop_choice_label]
        try:
            with open(json_path, 'r') as f:
                json_data = json.load(f)
                
                # Handle new array format (with apple_dus_characteristics key)
                if isinstance(json_data, dict) and "apple_dus_characteristics" in json_data:
                    characteristics_list = json_data["apple_dus_characteristics"]
                    # Convert to old format: {"characteristic_name": {"state": note, ...}, ...}
                    indian_rules = {}
                    for item in characteristics_list:
                        char_name = item.get("characteristic", "")
                        if char_name:
                            state_dict = {}
                            for state_item in item.get("states", []):
                                state = state_item.get("state", "")
                                note = state_item.get("note")
                                if state and note is not None:
                                    state_dict[state] = note
                            indian_rules[char_name] = state_dict
                # Handle old flat dictionary format
                elif isinstance(json_data, dict):
                    indian_rules = json_data
                else:
                    raise ValueError("Invalid JSON format")
                    
                indian_traits = list(indian_rules.keys())
        except Exception as e:
            st.error(f"❌ Error reading JSON rulebook: {e}")
            st.stop()
            
        # 2. Save file locally and detect type
        file_path = os.path.join("data/client_uploads", client_file.name)
        with open(file_path, "wb") as f:
            f.write(client_file.getbuffer())
        
        # Detect file type and route to appropriate extractor
        file_ext = os.path.splitext(client_file.name)[1].lower().strip('.')
        
        st.info(f"Extracting {len(indian_traits)} characteristics using  `{st.session_state.selected_model}`...")
        
        # Import the appropriate extractor based on file type
        if file_ext == 'pdf':
            from core.pdf_extractor import universal_pdf_extractor
            with st.spinner(f"Parsing PDF with {st.session_state.selected_model}..."):
                df_client = universal_pdf_extractor(file_path, st.session_state.selected_model)
        else:
            # Use universal extractor for CSV, Excel, TXT
            from core.universal_extractor import universal_file_extractor
            with st.spinner(f"📖 Reading {file_ext.upper()} file..."):
                df_client = universal_file_extractor(file_path, file_ext, st.session_state.selected_model)
        
        if df_client.empty:
            st.markdown("""
            <div class='status-error'>
            <strong>❌ Extraction Failed</strong><br><br>
            <strong>Troubleshooting:</strong><br>
            <strong>For PDF files:</strong><br>
            • Make sure Ollama is running: `ollama serve`<br>
            • Check the model is available: `ollama list`<br><br>
            <strong>For CSV/Excel/TXT files:</strong><br>
            • Ensure columns are labeled: Characteristic, State/Expression, Note/Number<br>
            • Check the file format is valid<br><br>
            Try with a different file format or check the terminal for logs.
            </div>
            """, unsafe_allow_html=True)
        else:
            progress_placeholder = st.empty()
            progress_placeholder.markdown(f"<div class='status-success'>Extracted {len(df_client)} characteristics</div>", unsafe_allow_html=True)
            
            with st.spinner(f"Processing & analyzing {len(df_client)} traits..."):
                output_rows = []
                progress_bar = st.progress(0)
                
                for index, row in df_client.iterrows():
                    # Update progress
                    progress_bar.progress((index + 1) / len(df_client))
                    
                    f_trait = row.get('Foreign Trait', '')
                    f_state = row.get('Foreign State', '')
                    f_note_raw = row.get('Foreign Note', None)
                    
                    if pd.isna(f_trait) or f_trait == "": 
                        continue
                    
                    f_note = extract_valid_integer(f_note_raw)
                    
                    # Core Mapping Engine (Memory -> LLM fallback)
                    mapped_i_trait = map_trait_with_llm(f_trait, indian_traits, st.session_state.selected_model)
                    
                    action_flag = "OK"
                    final_note = f_note
                    
                    if mapped_i_trait in indian_traits:
                        save_synonym(f_trait, mapped_i_trait) # Save to memory
                        
                        # Fetch the dictionary of allowed states and notes from our JSON
                        # e.g., {"weak": 3, "medium": 5, "strong": 7}
                        trait_rules = indian_rules[mapped_i_trait]
                        valid_notes = list(trait_rules.values())
                        
                        state_matched = False
                        
                        # Phase A: Check for intermediate states first
                        if pd.notna(f_state) and str(f_state).strip():
                            f_state_str = str(f_state).strip()
                            f_state_clean = f_state_str.lower()
                            
                            # Detect intermediate/composite states
                            intermediate_keywords = [' to ', ' and ', ' or ', 'intermediate', 'range', 'between', '-']
                            is_intermediate = any(keyword in f_state_clean for keyword in intermediate_keywords)
                            
                            if is_intermediate:
                                # Flag intermediate state and require manual input
                                action_flag = f"FLAG: Intermediate state detected: '{f_state_str}' - Requires manual input"
                                final_note = None
                                state_matched = False
                            else:
                                # Phase B: Text-to-Note Auto-Matching (simple substring matching)
                                for i_state, i_note in trait_rules.items():
                                    if i_state.lower() in f_state_clean or f_state_clean in i_state.lower():
                                        final_note = i_note
                                        state_matched = True
                                        if f_note != final_note:
                                            action_flag = f"Auto-corrected note based on state match ('{f_state_str}' -> {i_note})"
                                        break
                                
                                # Phase C: Numeric Validation (if note was from foreign data)
                                if final_note is None and not state_matched:
                                    action_flag = f"FLAG: Could not determine valid note for state '{f_state_str}'"
                                    
                        # Phase D: Validate numeric note if provided
                        if final_note is not None and valid_notes and final_note not in valid_notes:
                            action_flag = f"FLAG: Foreign Note {final_note} ('{f_state}') not in allowed Indian states {valid_notes}"
                            final_note = None
                            
                    else:
                        action_flag = "FLAG: Trait mapping failed or unknown."
                        final_note = None

                    # Format remarks for clarity
                    remarks_display = action_flag
                    if "Intermediate state" in action_flag:
                        remarks_display = f"⚠️ {action_flag}"
                    elif "FLAG:" in action_flag:
                        remarks_display = f"🚩 {action_flag}"
                    elif "Auto-corrected" in action_flag:
                        remarks_display = f" {action_flag}"
                    elif action_flag == "OK":
                        remarks_display = "OK"
                    
                    output_rows.append({
                        "Characteristics": mapped_i_trait if mapped_i_trait != "NO_MATCH" else f_trait,
                        "Foreign Expression": f_state,
                        "Foreign Note": f_note,
                        "Characteristics variety value of candidate": final_note,
                        "Remarks": remarks_display,
                        "Characteristics value of reference variety": "" 
                    })

                # Persist the dataframe to session state
                st.session_state.processed_data = pd.DataFrame(output_rows)
                progress_bar.empty()

# --- Output and Editing UI ---
if st.session_state.processed_data is not None:
    st.markdown("<div class='section-header'> Review & Resolve Issues</div>", unsafe_allow_html=True)
    
    # Show summary statistics with better styling
    col1, col2, col3, col4 = st.columns(4)
    total_traits = len(st.session_state.processed_data)
    flagged_count = st.session_state.processed_data['Remarks'].str.contains('FLAG:', case=False, na=False).sum()
    intermediate_count = st.session_state.processed_data['Remarks'].str.contains('Intermediate state', case=False, na=False).sum()
    auto_corrected = st.session_state.processed_data['Remarks'].str.contains('Auto-corrected', case=False, na=False).sum()
    
    with col1:
        st.metric("Total Characteristics", total_traits)
    with col2:
        st.metric("Auto-corrected", auto_corrected, f"+{auto_corrected}")
    with col3:
        st.metric("Intermediate States", intermediate_count)
    with col4:
        st.metric("Other Issues", flagged_count)
        
    st.divider()
    
    # Show intermediate states with better styling
    intermediate_df = st.session_state.processed_data[st.session_state.processed_data['Remarks'].str.contains('Intermediate state', case=False, na=False)]
    if not intermediate_df.empty:
        st.markdown(f"### ⚠️ Intermediate States ({len(intermediate_df)})")
        st.markdown("*These characteristics have composite states (e.g., 'medium to strong') and require manual review:*")
        st.dataframe(intermediate_df, use_container_width=True, hide_index=True)
        st.divider()
    
    # Separate flagged rows for visibility with better styling
    flagged_df = st.session_state.processed_data[st.session_state.processed_data['Remarks'].str.contains('FLAG:', case=False, na=False)]
    if not flagged_df.empty:
        st.markdown(f"### 🚩 Issues to Review ({len(flagged_df)})")
        st.markdown("*These items need attention before export:*")
        st.dataframe(flagged_df, use_container_width=True, hide_index=True)
        st.divider()
    
    # Data Editor with instructions
    st.markdown("### Edit Values")
    st.markdown("*Modify the 'Characteristics variety value of candidate' column as needed. Other columns are read-only.*")
    
    edited_df = st.data_editor(
        st.session_state.processed_data, 
        use_container_width=True,
        hide_index=True,
        disabled=["Characteristics", "Foreign Expression", "Foreign Note", "Remarks", "Characteristics value of reference variety"]
    )
    
    st.divider()
    
    # --- Final Export Formatting (Template Merging) ---
    st.markdown("<div class='section-header'> Export to Master Template</div>", unsafe_allow_html=True)
    
    # Dynamically find the matching master CSV (e.g., templates/apples_master.csv)
    base_name = os.path.basename(crop_options_dict[crop_choice_label]).replace(".json", "")
    master_csv_path = f"templates/{base_name}_master.csv"
    
    try:
        # 1. Load the raw original template so we keep all its formatting (headers, etc.)
        df_export = pd.read_csv(master_csv_path, encoding="cp1252", header=1)
        
        # 2. Normalize characteristic names for better matching
        def normalize_char_name(characteristic):
            """Normalize characteristic name for matching"""
            if pd.isna(characteristic):
                return ""
            return str(characteristic).strip().lower().replace(":", "").replace("  ", " ")
        
        df_export['Clean_Char'] = df_export['Characteristics'].ffill().apply(normalize_char_name)
        
        # 3. Create mapping from normalized names in master CSV to row indices
        char_to_idx = {}
        for idx, char in enumerate(df_export['Clean_Char']):
            if char and char != "":
                char_to_idx[char] = idx
        
        # 4. Create a dictionary of our final edited values from the UI
        final_values_dict = {}
        matched_count = 0
        unmatched_characteristics = []
        
        for idx, row in edited_df.iterrows():
            original_char = row['Characteristics']
            normalized_char = normalize_char_name(original_char)
            value = row['Characteristics variety value of candidate']
            
            final_values_dict[normalized_char] = value
            
            # Check if this characteristic exists in master CSV
            if normalized_char in char_to_idx:
                matched_count += 1
            else:
                unmatched_characteristics.append(original_char)
        
        # 5. Map the candidate values back into the original template where trait names match
        df_export['Characteristics value of candidate variety'] = df_export['Clean_Char'].map(final_values_dict)
        
        # 6. Show matching summary with better layout
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Characteristics", len(edited_df))
        with col2:
            match_pct = int((matched_count/len(edited_df)*100)) if len(edited_df) > 0 else 0
            st.metric("Matched to Template", matched_count, f"{match_pct}%")
        with col3:
            st.metric("Not in Template", len(unmatched_characteristics))
        
        if unmatched_characteristics:
            st.warning(f"**{len(unmatched_characteristics)} characteristics from your data are not in the {crop_choice_label} template.**")
            with st.expander("View unmatched characteristics", expanded=False):
                for i, char in enumerate(unmatched_characteristics, 1):
                    st.text(f"{i}. {char}")
        
        st.divider()
        
        # 7. Drop our temporary cleaning column
        df_export = df_export.drop(columns=['Clean_Char'])
        
        csv_buffer = io.BytesIO()
        df_export.to_csv(csv_buffer, index=False)
        
        st.download_button(
            label=f"Download {crop_choice_label} Filled Template",
            data=csv_buffer.getvalue(),
            file_name=f"Filled_{crop_choice_label}_Template.csv",
            mime="text/csv",
            type="primary",
            use_container_width=True
        )
        
        st.markdown("""
        <div style='background: #e8f5e9; padding: 1rem; border-radius: 6px; border-left: 4px solid #4caf50; margin-top: 1rem;'>
        <strong>Ready to download!</strong> Your data has been matched and formatted according to the template for <strong>{}</strong>.
        </div>
        """.format(crop_choice_label), unsafe_allow_html=True)
        
    except FileNotFoundError:
        st.error(f"❌ Missing export template file: `{master_csv_path}`")