import streamlit as st
import pandas as pd
from rapidfuzz import process, fuzz
import google.generativeai as genai
import speech_recognition as sr
import os
import tempfile
from dotenv import load_dotenv
st.set_page_config(
    page_title="MediVoice Pro",
    page_icon="🩺",
    layout="wide",
)
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    st.error("❌ GEMINI_API_KEY not found. Please check your `.env` file.")
    st.sidebar.error("API Key Missing")
    st.stop()
else:
    st.sidebar.success("API Connected ✅")

genai.configure(api_key=api_key)
model = genai.GenerativeModel("gemini-2.5-flash")

@st.cache_data
def load_data(filepath):
    if not os.path.exists(filepath):
        return None
    
    try:
        df = pd.read_csv(
            filepath,
            header=None,
            names=["Brand_name", "Generic_name"],
            encoding="utf-8",
            dtype=str,
            on_bad_lines='skip'
        )

        df.dropna(subset=["Brand_name"], inplace=True)

        def clean_text(text):
            if not isinstance(text, str):
                return ""
            return text.replace('"', '').replace("'", "").strip()

        df['Brand_Clean'] = df['Brand_name'].apply(clean_text)
        df['Generic_Clean'] = df['Generic_name'].apply(clean_text)
        
        return df
    except Exception as e:
        st.error(f"Error reading CSV: {e}")
        return None

CSV_FILE = "MEDICATIONS-BRAND-GENERIC.csv"
df = load_data(CSV_FILE)

if df is None:
    st.warning(f"⚠️ Could not find `{CSV_FILE}`.")
    st.stop()

brand_list = df["Brand_Clean"].tolist()
generic_list = df["Generic_Clean"].tolist()

theme = st.sidebar.radio("🎨 Theme", ["🌙 Dark", "☀️ Light"], index=0)

with st.sidebar.expander("🔍 Preview medicine database"):
    st.caption("Showing first 20 medicines from your CSV.")
    st.dataframe(df.head(20))

if theme == "🌙 Dark":
    app_bg = """
    [data-testid="stAppViewContainer"] {
        background: radial-gradient(circle at top, #1f4fd8 0, #050816 55%, #02010a 100%);
        color: #f5f5f5;
    }
    """
    card_bg = "background: rgba(10, 14, 40, 0.8); color: #e5e7eb;"
    input_bg = "background: rgba(15,23,42,0.9); color: #e5e7eb;"
else:
    app_bg = """
    [data-testid="stAppViewContainer"] {
        background: radial-gradient(circle at top, #e0f2ff 0, #f8fafc 55%, #e2e8f0 100%);
        color: #0f172a;
    }
    """
    card_bg = "background: rgba(255, 255, 255, 0.90); color: #0f172a;"
    input_bg = "background: rgba(248,250,252,0.95); color: #0f172a;"

st.markdown(f"""
<style>
/* Global background */
{app_bg}

/* Hide Streamlit default menu & footer */
#MainMenu {{visibility: hidden;}}
footer {{visibility: hidden;}}

/* Center main block a bit */
.block-container {{
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1100px;
}}

/* Glassmorphism / Card */
.med-card {{
    {card_bg}
    border-radius: 20px;
    padding: 1.8rem 2rem;
    border: 1px solid rgba(148, 163, 255, 0.25);
    box-shadow: 0 18px 45px rgba(15, 23, 42, 0.35);
    backdrop-filter: blur(14px);
}}

/* Header title */
.med-title {{
    font-size: 2.4rem;
    font-weight: 800;
    letter-spacing: 0.06em;
    margin-bottom: 0.1rem;
    background: linear-gradient(90deg, #111827, #2563eb);
    -webkit-background-clip: text;
    color: transparent;
}}

.med-subtitle {{
    font-size: 0.95rem;
    color: #64748b;
}}

/* Dark mode adjust subtitle if needed */
[data-testid="stAppViewContainer"] .med-subtitle {{
    color: {("#c5d7ff" if theme == "🌙 Dark" else "#64748b")};
}}

/* Pills for badges */
.badge-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    margin-top: 0.7rem;
}}
.badge {{
    font-size: 0.72rem;
    padding: 0.25rem 0.7rem;
    border-radius: 999px;
    background: rgba(99, 132, 255, 0.15);
    border: 1px solid rgba(121, 162, 255, 0.35);
}}

/* Custom buttons */
.stButton>button {{
    border-radius: 999px;
    padding: 0.5rem 1.4rem;
    font-weight: 600;
    border: none;
    background: linear-gradient(135deg, #4f46e5, #22c1c3);
    color: white;
    box-shadow: 0 8px 18px rgba(0,0,0,0.35);
    cursor: pointer;
}}

.stButton>button:hover {{
    transform: translateY(-1px);
    box-shadow: 0 10px 22px rgba(0,0,0,0.5);
}}

/* Text input */
.stTextInput>div>div>input {{
    border-radius: 999px;
    border: 1px solid rgba(148, 163, 255, 0.6);
    {input_bg}
}}

/* Radio styling */
.stRadio>div {{
    background: rgba(148,163,255,0.08);
    padding: 0.8rem 1rem;
    border-radius: 14px;
    border: 1px solid rgba(148,163,255,0.3);
}}

/* Divider line */
hr {{
    border: none;
    border-top: 1px solid rgba(148,163,255,0.35);
    margin: 1.5rem 0;
}}

/* Result title */
.result-title {{
    font-size: 1.3rem;
    font-weight: 700;
    margin-bottom: 0.5rem;
    color: #1e293b;
}}

[data-testid="stAppViewContainer"] .result-title {{
    color: {("#e5ecff" if theme == "🌙 Dark" else "#1e293b")};
}}

/* Explanation markdown tweaks */
.med-explanation p {{
    font-size: 0.95rem;
}}
</style>
""", unsafe_allow_html=True)

def transcribe_audio_gemini():
    """Records audio and uses Gemini to transcribe."""
    r = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            st.info("🎙️ Listening... Speak clearly near your mic.")
            r.adjust_for_ambient_noise(source, duration=0.5)
            audio = r.listen(source, timeout=5, phrase_time_limit=5)
    except OSError:
        st.error("⚠️ No microphone found or it is not accessible.")
        return None
    except sr.WaitTimeoutError:
        st.warning("⚠️ No speech detected.")
        return None

    try:
        with st.spinner("🔄 Processing medical audio with Gemini..."):
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_audio:
                temp_audio.write(audio.get_wav_data())
                temp_path = temp_audio.name

            myfile = genai.upload_file(path=temp_path)

            prompt = """
            Listen to this audio carefully. It contains a medical drug name.
            Transcribe ONLY the drug name.
            If the user spells it out, combine the letters (e.g. "D-O-L-O" -> "Dolo").
            Do not add punctuation, extra words, or explanations.
            """
            result = model.generate_content([myfile, prompt])
            os.remove(temp_path)

            text = getattr(result, "text", "").strip()
            if not text:
                st.error("⚠️ Could not understand the audio.")
                return None
            return text
    except Exception as e:
        st.error(f"⚠️ Audio / AI Error: {e}")
        return None


def get_explanation(brand, generic):
    """Fetches explanation from Gemini"""
    prompt = f"""
    Explain this medicine simply for a patient.
    Brand: {brand}
    Generic: {generic}

    Structure:
    1. What is it?
    2. Key Uses
    3. How it works
    4. Safety Warning
    Make it easy to understand and avoid very technical language.
    """

    try:
        response = model.generate_content(prompt)
        return getattr(response, "text", "⚠️ Could not fetch explanation.")
    except Exception as e:
        return f"⚠️ Could not fetch explanation. Error: {e}"


def search_engine(query):
    """
    Uses 'token_set_ratio' to find the best partial matches.
    It returns the Top 10 matches directly (no hiding).
    """
    results = []

    b_matches = process.extract(query, brand_list, scorer=fuzz.token_set_ratio, limit=10)
    for name, score, idx in b_matches:
        results.append({
            "match_name": df.iloc[idx]["Brand_name"],
            "generic": df.iloc[idx]["Generic_name"],
            "score": score,
            "type": "Brand"
        })

    g_matches = process.extract(query, generic_list, scorer=fuzz.token_set_ratio, limit=10)
    for name, score, idx in g_matches:
        results.append({
            "match_name": df.iloc[idx]["Brand_name"],
            "generic": df.iloc[idx]["Generic_name"],
            "score": score,
            "type": "Generic Match"
        })

    seen = set()
    unique_results = []

    results.sort(key=lambda x: x['score'], reverse=True)

    for r in results:
        key = f"{r['match_name']}|{r['generic']}"
        if key not in seen:
            unique_results.append(r)
            seen.add(key)

    return unique_results[:10]

if 'results' not in st.session_state:
    st.session_state.results = None
if 'query' not in st.session_state:
    st.session_state.query = ""

# UI LAYOUT 

st.markdown("""
<div class="med-card">
  <div>
    <div class="med-title">🩺 MediVoice Pro</div>
    <div class="med-subtitle">
        Speak or type a medicine name &mdash; get the closest match and a patient-friendly explanation.
    </div>
    <div class="badge-row">
        <span class="badge">🎤 Voice to Medicine</span>
        <span class="badge">🤖 Gemini-powered insights</span>
        <span class="badge">💊 Brand ↔ Generic Search</span>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

st.write("")  
left, right = st.columns([1.2, 1])

with left:
    st.markdown('<div class="med-card">', unsafe_allow_html=True)

    st.markdown("#### 🔎 Search medicine")

    col1, col2 = st.columns([1, 1.6])

    with col1:
        if st.button("🎙️ Voice Search"):
            text = transcribe_audio_gemini()
            if text:
                st.session_state.query = text
                st.session_state.results = search_engine(text)

    with col2:
        text_input = st.text_input(
            "Or type medicine name",
            value=st.session_state.query,
            placeholder="e.g. Dolo 650, Paracetamol..."
        )
        search_clicked = st.button("Search Text", key="search_text_btn")
        if search_clicked and text_input:
            st.session_state.query = text_input
            st.session_state.results = search_engine(text_input)

    if st.session_state.query:
        st.markdown(
            f"**Current query:** <code>{st.session_state.query}</code>",
            unsafe_allow_html=True
        )

    st.markdown("<hr/>", unsafe_allow_html=True)

    st.markdown("##### ℹ️ Tips")
    st.markdown(
        "- If voice search fails, try typing at least **3 letters** of the brand or generic.\n"
        "- Check the **confidence percentage** before selecting.\n"
        "- Always confirm with your doctor or pharmacist before using any medicine."
    )

    st.markdown("</div>", unsafe_allow_html=True)

with right:
    st.markdown('<div class="med-card">', unsafe_allow_html=True)

    if st.session_state.results:
        results = st.session_state.results

        if results[0]['score'] < 50:
            st.warning("⚠️ Low match confidence. Please check the list carefully.")

        options = [
            f"{r['match_name']}  •  Generic: {r['generic']}  •  Confidence: {r['score']}%"
            for r in results
        ]

        st.markdown("#### 📋 Matches found")
        selected_option = st.radio(
            "Select the correct medicine:",
            options,
            index=0
        )

        idx = options.index(selected_option)
        selected_data = results[idx]

        st.markdown(
            f"✅ You selected **{selected_data['match_name']}** "
            f"(Generic: **{selected_data['generic']}**)"
        )

        if st.button("Analyze Medicine 💊", key="analyze_btn"):
            st.markdown("<hr/>", unsafe_allow_html=True)
            st.markdown(
                f"<div class='result-title'>🧠 Medical summary</div>",
                unsafe_allow_html=True
            )
            with st.spinner("Generating medical summary with Gemini..."):
                explanation = get_explanation(
                    selected_data['match_name'],
                    selected_data['generic']
                )
                st.markdown(
                    f"<div class='med-explanation'>{explanation}</div>",
                    unsafe_allow_html=True
                )

    elif st.session_state.results == []:
        st.error("No matches found. Try re-typing the name or using a simpler spelling.")
    else:
        st.markdown("#### 📋 No search yet")
        st.markdown(
            "Start by using **Voice Search** or typing a medicine name on the left."
        )

    st.markdown("</div>", unsafe_allow_html=True)
