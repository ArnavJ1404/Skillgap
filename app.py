"""
app.py - SkillBridge v2
========================
Warm beige/brown editorial theme.
Two-column layout: left = full audit + roadmap, right = Coach Bridge panel.
No static SQL database - all intelligence is RAG-grounded via Gemini.
"""

import os  # os is used to read environment variables (like API keys) from the system
import streamlit as st  # streamlit is the core web framework used to build the entire frontend UI
from dotenv import load_dotenv  # load_dotenv reads the local .env file where secret API keys are stored
from resume_parser import extract_text_from_pdf  # Imports our custom function to convert uploaded PDFs into raw text
from agent_optimizer import AgenticCareerCoach, SCORECARD_AXES  # Imports the core AI engine and the metrics we score candidates on

# ---------------------------------------------------------------------------- #
# Load API key — two sources, priority order:
#   1. Streamlit Cloud Secrets (when deployed on streamlit.io)
#   2. Local .env file (when running on your own machine)
# The key is NEVER stored in the repo itself.
# ---------------------------------------------------------------------------- #
# Automatically search for a .env file in the folder and load its contents into memory
load_dotenv()  

def _load_api_key() -> str:
    """Helper function to securely fetch the API key, checking cloud secrets first, then local files."""
    # On Streamlit Cloud, secrets are injected via the dashboard
    try:
        # Attempt to read the key from Streamlit's cloud secrets manager
        key = st.secrets.get("GEMINI_API_KEY", "")
        if key:
            # If found, strip any accidental spaces and return it
            return key.strip()
    except Exception:
        # If st.secrets isn't configured (meaning we are running locally), just ignore the error
        pass  
    # Fall back to checking the local environment variables loaded from the .env file
    return os.getenv("GEMINI_API_KEY", "").strip()

# Call the helper function and store the API key in a global variable
ENV_API_KEY = _load_api_key()

# ---------------------------------------------------------------------------- #
# Page Config
# ---------------------------------------------------------------------------- #
# Configure the global settings for the Streamlit web app
st.set_page_config(
    page_title="SkillBridge - Career War Room",  # The text that appears in the browser tab
    page_icon="🎯",  # The emoji icon in the browser tab
    layout="wide",  # Forces the app to stretch across the whole monitor instead of being a narrow column
    initial_sidebar_state="expanded",  # Ensures the left sidebar menu starts open
)

# ---------------------------------------------------------------------------- #
# CSS - Warm Beige / Brown Theme
# ---------------------------------------------------------------------------- #
# Inject raw CSS into the Streamlit app to completely override its default look and feel
st.markdown("""
<style>
/* Import premium typography fonts from Google Fonts */
@import url('https://fonts.googleapis.com/css2?family=Lora:ital,wght@0,400;0,600;0,700;1,400&family=Inter:wght@300;400;500;600;700&display=swap');

/* Hide the default Streamlit colored line decoration at the top of the screen */
[data-testid="stDecoration"] { display: none !important; }
/* Hide the default Streamlit footer ('Made with Streamlit') */
footer { display: none !important; }

/* 
   ========================================================
   NOTE: I have minimized line-by-line comments for the CSS 
   section to focus on the Python execution flow, but this 
   entire block styles the dark header, the beige background, 
   the custom cards, and the interactive timeline flowchart.
   ======================================================== 
*/
header, [data-testid="stHeader"], [data-testid="stAppHeader"], .stAppHeader, [data-testid="stAppHeader"] > div, .stAppHeader > div { background-color: #2C1A0E !important; background: #2C1A0E !important; border-bottom: 1px solid #1A0F08 !important; }
header *, [data-testid="stHeader"] *, [data-testid="stAppHeader"] *, .stAppHeader * { color: #FFFFFF !important; }
header svg, header svg path, header svg polyline, [data-testid="stHeader"] svg, [data-testid="stHeader"] svg path, [data-testid="stHeader"] svg polyline, [data-testid="stAppHeader"] svg, [data-testid="stAppHeader"] svg path, [data-testid="stAppHeader"] svg polyline, .stAppHeader svg, .stAppHeader svg path, .stAppHeader svg polyline { color: #FFFFFF !important; fill: #FFFFFF !important; stroke: #FFFFFF !important; }
[data-testid="collapsedControl"], [data-testid="stSidebarCollapseButton"], button[data-testid="collapsedControl"], button[data-testid="stSidebarCollapseButton"] { color: #FFFFFF !important; background-color: transparent !important; border: none !important; display: flex !important; visibility: visible !important; opacity: 1 !important; z-index: 100000 !important; }
[data-testid="collapsedControl"]:hover, [data-testid="stSidebarCollapseButton"]:hover { background-color: rgba(255, 255, 255, 0.15) !important; border-radius: 8px !important; }
.main .block-container { padding-top: 0.5rem !important; padding-bottom: 1rem !important; max-width: 100% !important; }
html, body { background-color: #F5F0E8 !important; }
.stApp { background-color: #F5F0E8 !important; font-family: 'Inter', sans-serif !important; }
p, li, td, th, label, small { color: #2C1A0E !important; font-family: 'Inter', sans-serif !important; }
[data-testid="stSidebar"] { background-color: #EDE7D9 !important; border-right: 2px solid #D4C5B0 !important; }
[data-testid="stSidebar"] label, [data-testid="stSidebar"] p, [data-testid="stSidebar"] span:not([class*="icon"]) { color: #2C1A0E !important; }
[data-testid="stSidebar"] a { color: #8B5E3C !important; }
h1, h2, h3, h4 { font-family: 'Lora', serif !important; color: #2C1A0E !important; }
h1 { font-size: 1.85rem !important; font-weight: 700 !important; }
h2 { font-size: 1.4rem !important; font-weight: 600 !important; }
h3 { font-size: 1.1rem !important; font-weight: 600 !important; }
.card { background: #FFFFFF; border-radius: 16px; padding: 1.4rem 1.6rem; box-shadow: 0 2px 16px rgba(44, 26, 14, 0.07); margin-bottom: 1.25rem; border: 1px solid #E4DDD3; }
.section-label { font-family: 'Lora', serif; font-size: 0.95rem; font-weight: 700; color: #8B5E3C !important; letter-spacing: 0.1em; text-transform: uppercase; margin-bottom: 0.8rem; display: block; }
.tag { display:inline-block; background:#F0EBE3; color:#6F4A2E !important; border-radius:20px; padding:4px 14px; font-size:0.9rem; font-weight:500; margin:3px 4px 3px 0; border:1px solid #D4C5B0; }
.tag-gold { background:#FFF8EE; color:#A0622A !important; border:1px solid #F0C87A; }
.tag-blue { background:#EFF6FF; color:#1E40AF !important; border:1px solid #BFDBFE; }
.score-wrap { margin-bottom: 1.25rem; }
.score-label-row { display:flex; justify-content:space-between; align-items:baseline; margin-bottom:6px; }
.score-label-text { font-size:1.05rem; font-weight:600; color:#3D2810 !important; }
.score-num { font-family:'Lora',serif; font-size:1.25rem; font-weight:700; }
.score-bar-bg { background:#EDE7D9; border-radius:99px; height:11px; overflow:hidden; }
.score-bar-fill { height:11px; border-radius:99px; }
.score-insight { font-size:1.05rem; color:#4A3525 !important; margin-top:8px; line-height:1.5; }
.user-bubble { background:#8B5E3C; color:#FFFFFF !important; border-radius:18px 18px 4px 18px; padding:0.75rem 1.1rem; margin:0.4rem 0 0.4rem 10%; font-size:1.05rem; line-height:1.5; word-wrap:break-word; }
.coach-bubble { background:#F5F0E8; color:#2C1A0E !important; border-radius:18px 18px 18px 4px; padding:0.75rem 1.1rem; margin:0.4rem 10% 0.4rem 0; font-size:1.05rem; line-height:1.5; border:1px solid #E4DDD3; word-wrap:break-word; }
.highlight-box { background:linear-gradient(135deg,#FFF8EE,#FFF2DD); border-left:5px solid #C4956A; border-radius:0 12px 12px 0; padding:1rem 1.25rem; margin-bottom:1.25rem; font-size:1.1rem; color:#5C3A1E !important; line-height:1.6; }
.redflag-box { background:#FFF5F5; border-left:5px solid #F87171; border-radius:0 10px 10px 0; padding:0.6rem 1rem; font-size:1.05rem; color:#7F1D1D !important; margin:0.35rem 0; line-height:1.5; }
[data-testid="stExpander"] { background-color: transparent !important; border: none !important; box-shadow: none !important; }
[data-testid="stExpander"] div[role="button"] { background-color: transparent !important; border: 1px solid #E4DDD3 !important; border-radius: 12px !important; }
[data-testid="stExpander"] div[data-testid="stExpanderDetails"] { background-color: #FFFFFF !important; border-radius: 16px !important; padding: 1.5rem !important; box-shadow: 0 2px 16px rgba(44, 26, 14, 0.07) !important; border: 1px solid #E4DDD3 !important; margin-top: 0.5rem !important; }
.timeline-container { position: relative; padding-left: 2rem; margin-top: 1rem; margin-bottom: 2rem; }
.timeline-container::before { content: ''; position: absolute; top: 0; bottom: 0; left: 8px; width: 3px; background: #E4DDD3; border-radius: 3px; }
.timeline-item { position: relative; margin-bottom: 2rem; }
.timeline-marker { position: absolute; left: -2rem; top: 0.25rem; width: 19px; height: 19px; border-radius: 50%; background: #8B5E3C; border: 3px solid #FFF8EE; box-shadow: 0 0 0 2px #E4DDD3; z-index: 1; }
.timeline-content { background: #FFFFFF; border: 1px solid #E4DDD3; border-radius: 12px; padding: 1.2rem 1.5rem; box-shadow: 0 2px 10px rgba(44, 26, 14, 0.05); }
.timeline-timeframe { font-size: 0.85rem; font-weight: 700; color: #C4956A; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.4rem; }
.timeline-title { font-family: 'Lora', serif; font-size: 1.25rem; font-weight: 700; color: #2C1A0E; margin-bottom: 0.75rem; }
.timeline-task { font-size: 1rem; color: #4A3525; line-height: 1.6; margin-bottom: 0.4rem; padding-left: 1.2rem; position: relative; }
.timeline-task::before { content: '→'; position: absolute; left: 0; color: #8B5E3C; font-weight: 700; }
.stButton > button[kind="primary"] { background-color: #8B5E3C !important; color: #FFFFFF !important; border-radius: 12px !important; border: none !important; font-family: 'Inter', sans-serif !important; font-weight: 600 !important; box-shadow: 0 2px 8px rgba(139,94,60,0.2) !important; }
.stButton > button[kind="primary"]:hover { background-color: #6F4A2E !important; }
.stButton > button[kind="secondary"], .stButton > button:not([kind="primary"]) { background-color: #FFFFFF !important; color: #2C1A0E !important; border: 1px solid #C4A882 !important; border-radius: 10px !important; font-family: 'Inter', sans-serif !important; }
.stButton > button[kind="secondary"]:hover { border-color: #8B5E3C !important; color: #8B5E3C !important; }
[data-testid="stFormSubmitButton"] button, button[data-testid="stFormSubmitButton"] { background-color: #8B5E3C !important; color: #FFFFFF !important; border: none !important; border-radius: 10px !important; font-family: 'Inter', sans-serif !important; font-weight: 600 !important; padding: 0.55rem 1.2rem !important; }
[data-testid="stFormSubmitButton"] button *, button[data-testid="stFormSubmitButton"] * { color: #FFFFFF !important; }
[data-testid="stFormSubmitButton"] button:hover, button[data-testid="stFormSubmitButton"]:hover { background-color: #6F4A2E !important; }
input[type=text], .stTextInput input, .stTextArea textarea { background: #FFFFFF !important; border: 1px solid #C4A882 !important; border-radius: 10px !important; color: #2C1A0E !important; font-family: 'Inter', sans-serif !important; font-size: 0.88rem !important; }
.stTextInput input::placeholder, .stTextArea textarea::placeholder { color: #B8A898 !important; }
.stTextInput input:focus, .stTextArea textarea:focus { border-color: #8B5E3C !important; box-shadow: 0 0 0 2px rgba(139,94,60,0.15) !important; }
[data-testid="stMultiSelect"] > div { background: #FFFFFF !important; border: 1px solid #C4A882 !important; border-radius: 10px !important; }
[data-testid="stMultiSelect"] span { color: #2C1A0E !important; }
div[role="listbox"] li, div[data-baseweb="menu"] li, [data-baseweb="popover"] li, div[role="listbox"] [role="option"], div[data-baseweb="menu"] [role="option"] { color: #F5F0E8 !important; }
div[role="listbox"] li *, div[data-baseweb="menu"] li *, [data-baseweb="popover"] li *, div[role="listbox"] [role="option"] *, div[data-baseweb="menu"] [role="option"] * { color: #F5F0E8 !important; }
div[role="listbox"] li:hover, div[data-baseweb="menu"] li:hover, [data-baseweb="popover"] li:hover, div[role="listbox"] [role="option"]:hover, div[data-baseweb="menu"] [role="option"]:hover { background-color: #313A43 !important; color: #FFFFFF !important; }
div[role="listbox"] li:hover *, div[data-baseweb="menu"] li:hover *, [data-baseweb="popover"] li:hover *, div[role="listbox"] [role="option"]:hover *, div[data-baseweb="menu"] [role="option"]:hover * { color: #FFFFFF !important; }
[data-testid="stFileUploader"] section { background: #FFFFFF !important; border: 2px dashed #C4A882 !important; border-radius: 12px !important; padding: 1.5rem !important; }
[data-testid="stFileUploader"] button { background-color: #8B5E3C !important; color: #FFFFFF !important; border-radius: 8px !important; padding: 0.4rem 1rem !important; border: none !important; }
[data-testid="stFileUploader"] button * { color: #FFFFFF !important; }
[data-testid="stFileUploader"] label { font-weight: 600 !important; color: #2C1A0E !important; }
[data-testid="stExpander"] { background: #FFFFFF !important; border: 1px solid #E4DDD3 !important; border-radius: 14px !important; }
[data-testid="stExpander"] summary { font-weight: 600 !important; color: #3D2810 !important; background: #FFFFFF !important; }
[data-testid="stStatusWidget"] { background: #FFFFFF !important; border: 1px solid #E4DDD3 !important; border-radius: 14px !important; }
.stMarkdown p, .stMarkdown li, .stMarkdown strong { color: #2C1A0E !important; }
.stMarkdown a { color: #8B5E3C !important; }
.stMarkdown code { background: #F0EBE3 !important; color: #5C3A1E !important; border-radius: 4px; padding: 1px 5px; }
.stCaption, [data-testid="stCaption"] { color: #7A6353 !important; font-size: 0.8rem !important; }
hr { border-color: #D4C5B0 !important; opacity: 0.5 !important; }
::-webkit-scrollbar { width: 5px; }
::-webkit-scrollbar-track { background: #F5F0E8; }
::-webkit-scrollbar-thumb { background: #C4A882; border-radius: 99px; }
</style>
""", unsafe_allow_html=True)



# ---------------------------------------------------------------------------- #
# Constants
# ---------------------------------------------------------------------------- #
# Hardcode a sorted list of highly sought-after companies to populate the dropdown menu
POPULAR_COMPANIES = sorted([
    "Bain & Company", "McKinsey & Company", "BCG", "ZS Associates",
    "Deloitte", "PwC", "EY", "KPMG", "Accenture", "Oyo",
    "Zomato", "Swiggy", "Flipkart", "Amazon", "Google", "Microsoft",
    "Goldman Sachs", "JP Morgan", "Morgan Stanley", "Mastercard", "American Express",
    "Gartner", "Meesho", "PayTM", "Landmark Group"
])

# Hardcode a sorted list of common roles to populate the dropdown menu
POPULAR_ROLES = sorted([
    "Data Scientist", "Product Manager", "Software Engineer", "Management Consultant",
    "Business Analyst", "Marketing Manager", "HR Manager", "Financial Analyst",
    "Machine Learning Engineer", "Frontend Developer", "Backend Developer", "Full Stack Developer",
    "UI/UX Designer", "Product Designer", "Operations Manager", "Sales Manager",
    "Supply Chain Analyst", "Investment Banker", "Electronics Engineer", "Hardware Engineer",
    "Cloud Architect", "DevOps Engineer", "Cybersecurity Analyst", "Data Analyst",
    "Data Engineer", "Growth Hacker", "Project Manager", "Scrum Master",
    "Technical Program Manager", "Corporate Strategist", "Risk Analyst"
])

# ---------------------------------------------------------------------------- #
# Session State
# ---------------------------------------------------------------------------- #
# Streamlit re-runs the entire script from top to bottom every time a user clicks a button.
# "st.session_state" is a special dictionary that survives these re-runs, acting as our app's memory.
# Loop through all our required variables and initialize them if they don't exist yet.
for key, default in {
    "analyzed": False, "profile": None, "scorecard": None, "roadmap": None,
    "coach_history": [], "coach_init_done": False,
    "stored_api_key": ENV_API_KEY, "stored_companies": [], "stored_timeline": "4 Weeks",
    "stored_roles": [],
}.items():
    # If the key isn't in memory yet (e.g. app just opened), add it with the default value
    if key not in st.session_state:
        st.session_state[key] = default

# ---------------------------------------------------------------------------- #
# Sidebar
# ---------------------------------------------------------------------------- #
# Everything inside this 'with' block renders in the left-hand collapsible sidebar
with st.sidebar:
    # App Title
    st.markdown("## 🎯 SkillBridge")
    # Subtitle
    st.caption("Your personal career war room")
    # Draw a horizontal line
    st.divider()

    # Section 1: Resume Upload
    st.markdown('<span class="section-label">📄 Your Resume</span>', unsafe_allow_html=True)
    # The built-in file upload widget, restricted to PDFs only
    uploaded_file = st.file_uploader(
        "Upload PDF resume", type=["pdf"], label_visibility="collapsed",
        help="We extract your full story — projects, leadership, CGPA, everything.",
    )
    st.divider()

    # Section 2: Target Companies
    st.markdown('<span class="section-label">🏢 Target Companies</span>', unsafe_allow_html=True)
    st.caption("Pick from the list or type any company not shown")
    # Try block handles differences in Streamlit versions
    try:
        # The multi-select dropdown allowing the user to pick multiple companies
        target_companies = st.multiselect(
            "Companies", options=POPULAR_COMPANIES, default=[],
            placeholder="Bain, PwC, Zomato...", label_visibility="collapsed",
            accept_new_options=True,  # Streamlit 1.35+ feature allowing users to type custom names
        )
    # If the user is on an older version of Streamlit that doesn't support accept_new_options
    except TypeError:
        # Fallback multi-select
        target_companies = st.multiselect(
            "Companies", options=POPULAR_COMPANIES, default=[],
            placeholder="Bain, PwC, Zomato...", label_visibility="collapsed",
        )
        # Provide a manual text box to type a custom company
        extra = st.text_input("Add another company", placeholder="Type any firm...")
        # If they typed something, append it to the list
        if extra.strip():
            target_companies = list(target_companies) + [extra.strip()]
    st.divider()

    # Section 3: Target Role
    st.markdown('<span class="section-label">🎯 Target Role</span>', unsafe_allow_html=True)
    st.caption("What job are you aiming for?")
    # Same try-except logic for the roles multi-select
    try:
        target_roles = st.multiselect(
            "Roles", options=POPULAR_ROLES, default=[],
            placeholder="e.g. Data Scientist, HR Manager...", label_visibility="collapsed",
            accept_new_options=True,
        )
    except TypeError:
        target_roles = st.multiselect(
            "Roles", options=POPULAR_ROLES, default=[],
            placeholder="e.g. Data Scientist, HR Manager...", label_visibility="collapsed",
        )
        extra_role = st.text_input("Add another role", placeholder="Type any role...")
        if extra_role.strip():
            target_roles = list(target_roles) + [extra_role.strip()]
    st.divider()

    # API Key Warning Check
    # We grab the key from our global variable
    api_key = ENV_API_KEY
    # If it's completely blank, we pop a warning directly into the sidebar so the user knows why it won't work
    if not api_key:
        st.warning(
            "⚠️ **API key not found.**\n\n"
            "Add `GEMINI_API_KEY=your_key` to the `.env` file in the project folder.",
            icon="🔑",
        )
    st.divider()

    # Section 4: Timeline
    st.markdown('<span class="section-label">⏳ Preparation Timeline</span>', unsafe_allow_html=True)
    st.caption("How much time do you have?")
    # A single-select dropdown (selectbox) to choose the roadmap duration
    prep_timeline = st.selectbox(
        "Timeline", 
        options=["1 Week", "2 Weeks", "4 Weeks", "3 Months", "6 Months"], 
        index=2, label_visibility="collapsed"  # Defaults to index 2 ("4 Weeks")
    )
    st.divider()

    # The main CTA (Call To Action) button to trigger the LLM agent pipeline
    analyze_btn = st.button("🚀 Run Full Analysis", use_container_width=True, type="primary")
    # If the user clicks the button
    if analyze_btn:
        # Double-check they actually have an API key configured before launching the heavy jobs
        if not api_key:
            # Show a loud error and immediately stop the script from running further
            st.error("⚠️ No API key found. Add `GEMINI_API_KEY=your_key` to the `.env` file and restart the app.")
            st.stop()
        
        # Save all the current sidebar inputs into the session_state memory
        st.session_state.stored_api_key = api_key.strip()
        st.session_state.stored_companies = list(target_companies)
        st.session_state.stored_timeline = prep_timeline
        st.session_state.stored_roles = list(target_roles)
        
        # Reset any previous analysis data in memory (so we start fresh)
        st.session_state.profile = None
        st.session_state.scorecard = None
        st.session_state.roadmap = None
        st.session_state.coach_history = []
        st.session_state.coach_init_done = False
        
        # Flip the 'analyzed' flag to True. This tells the app to hide the landing page and show the results dashboard.
        st.session_state.analyzed = True

# ---------------------------------------------------------------------------- #
# Landing Page
# ---------------------------------------------------------------------------- #
# If the user hasn't clicked "Run Full Analysis" yet...
if not st.session_state.analyzed:
    # Create 3 columns, putting most of the width in the middle column to center the content beautifully
    _, mid, _ = st.columns([1, 4, 1])
    with mid:
        # Render the massive, beautiful landing page title and description using custom HTML
        st.markdown(
            "<div style='text-align:center; padding:3rem 0 1.5rem;'>"
            "<div style='font-size:4.5rem; margin-bottom:0.8rem;'>🎯</div>"
            "<div style='font-family:\"Lora\",serif; font-size:3.2rem; font-weight:700;"
            " color:#2C1A0E; margin-bottom:0.35rem; line-height:1.15;'>SkillBridge</div>"
            "<div style='font-family:\"Lora\",serif; font-size:1.5rem; font-weight:600;"
            " color:#8B5E3C; letter-spacing:0.05em; margin-bottom:1.3rem;'>Career War Room</div>"
            "<p style='font-size:1.05rem; color:#5C3A1E; max-width:520px; margin:0 auto;"
            " line-height:1.8; font-family:Inter,sans-serif;'>"
            "Upload your resume, pick your target companies, and get a "
            "<strong>360&#176; audit of your entire story</strong> &mdash; "
            "leadership, projects, academics &mdash; not just a skills checklist."
            "</p></div>",
            unsafe_allow_html=True,
        )

        # Create a 4-column grid for the feature highlight cards
        c1, c2, c3, c4 = st.columns(4)
        # Reusable CSS for the feature cards
        _card = "background:#FFFFFF;border-radius:16px;padding:1.4rem 1rem;border:1px solid #E4DDD3;box-shadow:0 2px 14px rgba(44,26,14,0.07);text-align:center;"
        # Loop through a list of features, unpacking the column layout and text dynamically
        for col, icon, title, desc in [
            (c1, "📄", "Upload Resume",    "PDF parsed holistically — every section, every achievement"),
            (c2, "🏢", "Pick Companies",   "Type any firm — Bain, PwC, Zomato or beyond"),
            (c3, "📊", "5-Axis Scorecard", "Calibrated to each company's real hiring bar"),
            (c4, "🤝", "Career Coach",     "Always-on AI coach in a live right panel"),
        ]:
            # Render each card inside its respective column
            with col:
                st.markdown(
                    f"<div style='{_card}'>"
                    f"<div style='font-size:2rem;margin-bottom:0.6rem;'>{icon}</div>"
                    f"<div style='font-weight:700;font-size:0.88rem;color:#3D2810;margin-bottom:0.4rem;'>{title}</div>"
                    f"<div style='font-size:0.76rem;color:#7A6353;line-height:1.5;'>{desc}</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

        # Prompt the user to use the sidebar
        st.markdown(
            "<div style='text-align:center;margin-top:2rem;font-size:0.95rem;color:#8B5E3C;font-weight:500;'>"
            "&#8592; Upload your resume &amp; pick companies in the sidebar to begin"
            "</div>",
            unsafe_allow_html=True,
        )
    # Stop the entire script here. Everything below this line will NOT execute until the user clicks the Analyze button.
    st.stop()

# ---------------------------------------------------------------------------- #
# Restore session values (persists through chat reruns)
# ---------------------------------------------------------------------------- #
# If we passed the st.stop() above, it means the user clicked Analyze!
# Pull their choices out of the session state memory
_api_key   = st.session_state.stored_api_key or api_key
_companies = st.session_state.stored_companies or list(target_companies)
_timeline  = st.session_state.stored_timeline or "4 Weeks"
_roles     = st.session_state.stored_roles or []

# Instantiate our central AI brain (AgenticCareerCoach) from agent_optimizer.py
coach_obj  = AgenticCareerCoach(_api_key)

# ---------------------------------------------------------------------------- #
# The Core LLM Analysis Pipeline (Runs exactly once when the button is pressed)
# ---------------------------------------------------------------------------- #
# We only want to run this massive analysis if the profile hasn't been extracted yet
if st.session_state.profile is None:
    # PRE-FLIGHT CHECK: Before we do anything, let's ping the AI server to make sure it's awake
    is_healthy, health_err = coach_obj.check_health()
    # If the server is down (e.g. Google's API is rate-limiting us)
    if not is_healthy:
        # Show a massive red error box explaining exactly how to fix it
        st.error(
            f"⚠️ **AI Server is not responsive right now.**\n\n"
            f"**Error Details:** `{health_err}`\n\n"
            f"**How to solve this:**\n"
            f"1. **Wait and Retry:** If using Gemini free tier, Google's server is temporarily overloaded (503). Wait 1–2 minutes and click **'Run Full Analysis'** again.\n"
            f"2. **Switch Key:** You can paste a free **Groq** API key (starts with `gsk_`) or an **OpenAI** key (starts with `sk-`) in the sidebar to bypass Google's rate limits instantly."
        )
        # Reset the analyzed flag to push them back to the landing page so they can change their API key
        st.session_state.analyzed = False  
        # Kill the script execution
        st.stop()

    # If the server is healthy, we proceed!
    resume_text = ""
    # If the user actually uploaded a PDF
    if uploaded_file is not None:
        try:
            # Crack open the PDF and extract all the text using our resume_parser script
            resume_text = extract_text_from_pdf(uploaded_file.read())
        except Exception as e:
            # If the PDF is corrupted, show a warning but don't crash the app
            st.warning(f"Could not read PDF: {e}. Running without resume text.")

    # If they didn't upload a PDF, or if it was empty/corrupted
    if not resume_text.strip():
        # Inject a dummy text string so the LLM has something to analyze (fallback mode)
        resume_text = "No resume provided. Evaluate as a general university student targeting first placement."

    # Open a visually pleasing "Status" widget that shows a spinner and updates as it progresses
    with st.status("🔍 Analysing your full profile...", expanded=True) as status:
        
        # Step 1: Agent 1 (Profile Extractor)
        st.write("📖 Extracting your story from the resume...")
        # Send the raw resume text to the LLM to get structured JSON back
        profile = coach_obj.extract_full_profile(resume_text)
        # Save it into memory
        st.session_state.profile = profile
        st.write("✅ Profile extracted — name, CGPA, skills, leadership, projects")

        # Step 2: Agent 2 (Scorecard Generator)
        companies_label = ", ".join(_companies) if _companies else "top MNCs"
        roles_label = ", ".join(_roles) if _roles else "General Role"
        st.write(f"📊 Scoring against {companies_label} hiring bar for {roles_label}...")
        # Send the parsed profile + target jobs to the LLM to get the 5-axis scorecard
        scorecard = coach_obj.generate_scorecard(profile, _companies, _roles)
        # Save it into memory
        st.session_state.scorecard = scorecard
        st.write("✅ Scorecard ready")

        # Step 3: Agent 3 (Roadmap Generator)
        st.write(f"🗺 Building your personalised {_timeline} roadmap...")
        # Send everything to the LLM to generate the week-by-week timeline JSON
        roadmap = coach_obj.generate_roadmap(profile, _companies, _timeline, _roles)
        # Save it into memory
        st.session_state.roadmap = roadmap
        st.write("✅ Roadmap complete")

        # Once all 3 agents have successfully run, turn the spinner into a green checkmark box
        status.update(label="✅ Analysis complete!", state="complete", expanded=False)

# ---------------------------------------------------------------------------- #
# Pull cached data (Used by the UI code below to render everything)
# ---------------------------------------------------------------------------- #
profile   = st.session_state.profile   or {}
scorecard = st.session_state.scorecard or {}
roadmap   = st.session_state.roadmap   or {}
name      = profile.get("name") or "Candidate"
companies_label = ", ".join(_companies) if _companies else "top MNCs"
role_label = ", ".join(_roles) if _roles else ""

# ---------------------------------------------------------------------------- #
# Page Header
# ---------------------------------------------------------------------------- #
# Create the top header section above the two columns
hc1, _ = st.columns([3, 1])
with hc1:
    # Say hello to the candidate by name
    st.markdown(f"## 👋 Hello, {name}!")
    # Show them what we are evaluating them against
    eval_text = f"Evaluated for: **{role_label}** at **{companies_label}**" if role_label else f"Evaluated against: **{companies_label}**"
    if _companies or role_label:
        st.caption(eval_text)
# Draw a horizontal line
st.divider()

# ---------------------------------------------------------------------------- #
# Two-Column Dashboard Layout
# ---------------------------------------------------------------------------- #
# Split the screen: 60% for the left panel (Audit), 40% for the right panel (Chat)
col_left, col_right = st.columns([3, 2], gap="large")

# ============================= LEFT PANEL ====================================
with col_left:

    # --- Full Profile Card ---
    st.markdown('<span class="section-label">Your Full Profile</span>', unsafe_allow_html=True)
    
    # Extract basic academic info from the profile dictionary (from Agent 1)
    degree = profile.get("degree") or "Degree not found"
    college = profile.get("college") or ""
    grad = profile.get("graduation_year") or ""
    cgpa = profile.get("cgpa")
    cgpa_str = f"{float(cgpa):.2f} / 10.0" if cgpa else "N/A"
    
    # Begin constructing raw HTML to build a beautiful "Card" for the profile
    profile_html = f'<div class="card">'
    # Academics Row
    profile_html += f'<div style="display:flex; justify-content:space-between; align-items:baseline; margin-bottom:1rem; border-bottom:1px solid #F0EBE3; padding-bottom:0.75rem;">'
    profile_html += f'  <div>'
    profile_html += f'    <div style="font-size:1.3rem; font-weight:700; color:#2C1A0E;">{degree}</div>'
    if college:
        profile_html += f'    <div style="font-size:1.1rem; color:#7A6353; margin-top:4px;">🏛 {college}' + (f' · Class of {grad}' if grad else '') + f'</div>'
    profile_html += f'  </div>'
    profile_html += f'  <div style="font-size:1.15rem; font-weight:700; color:#2C1A0E;">CGPA: <span style="color:#8B5E3C;">{cgpa_str}</span></div>'
    profile_html += f'</div>'
    
    # Skills Row (Rendered as pill-shaped tags)
    skills = profile.get("skills", [])
    if skills:
        profile_html += f'<div style="margin-bottom:1.2rem;">'
        profile_html += f'  <div style="font-size:0.95rem; font-weight:700; color:#8B5E3C; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:0.6rem;">Skills</div>'
        profile_html += "".join(f'<span class="tag">{s}</span>' for s in skills)
        profile_html += f'</div>'
        
    # Leadership Row (Rendered as gold tags)
    leadership = profile.get("leadership", [])
    if leadership:
        profile_html += f'<div style="margin-bottom:1.2rem;">'
        profile_html += f'  <div style="font-size:0.95rem; font-weight:700; color:#8B5E3C; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:0.6rem;">Leadership & Positions of Responsibility</div>'
        profile_html += "".join(f'<span class="tag tag-gold">🏅 {item}</span>' for item in leadership)
        profile_html += f'</div>'
        
    # Projects Row (Rendered as a bulleted list)
    projects = profile.get("projects", [])
    if projects:
        profile_html += f'<div style="margin-bottom:1.2rem;">'
        profile_html += f'  <div style="font-size:0.95rem; font-weight:700; color:#8B5E3C; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:0.6rem;">Projects</div>'
        profile_html += f'  <ul style="margin:0; padding-left:1.2rem; font-size:1.05rem; color:#2C1A0E; line-height:1.6;">'
        for p in projects:
            if isinstance(p, dict):
                n = p.get("name", "Untitled")
                d = (p.get("description") or "")
                # Truncate long descriptions to keep the UI clean
                d_trunc = f"{d[:140]}..." if len(d)>140 else d
                profile_html += f'    <li style="margin-bottom:0.3rem;"><strong>{n}</strong> — {d_trunc}</li>'
            else:
                profile_html += f'    <li style="margin-bottom:0.3rem;">{p}</li>'
        profile_html += f'  </ul>'
        profile_html += f'</div>'
        
    # 3-Column Split for Internships, Certifications, and Awards
    cols_data = []
    for key, label in [("internships", "Internships"), ("certifications", "Certifications"), ("awards", "Awards")]:
        items = profile.get(key, [])
        if items:
            cols_data.append((label, items))
            
    if cols_data:
        # Use flexbox to put them side-by-side
        profile_html += f'<div style="display:flex; gap:1.5rem; margin-bottom:1.2rem;">'
        for label, items in cols_data:
            profile_html += f'  <div style="flex:1; min-width:0;">'
            profile_html += f'    <div style="font-size:0.95rem; font-weight:700; color:#8B5E3C; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:0.6rem;">{label}</div>'
            profile_html += f'    <ul style="margin:0; padding-left:1.1rem; font-size:1.0rem; color:#2C1A0E; line-height:1.5;">'
            for it in items:
                profile_html += f'      <li style="margin-bottom:0.25rem;">{it}</li>'
            profile_html += f'    </ul>'
            profile_html += f'  </div>'
        profile_html += f'</div>'
        
    # Extracurriculars Row (Rendered as blue tags)
    extras = profile.get("extracurriculars", [])
    if extras:
        profile_html += f'<div style="margin-bottom:0.8rem;">'
        profile_html += f'  <div style="font-size:0.95rem; font-weight:700; color:#8B5E3C; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:0.6rem;">Extracurriculars</div>'
        profile_html += "".join(f'<span class="tag tag-blue">{e}</span>' for e in extras)
        profile_html += f'</div>'
        
    profile_html += f'</div>'
    # Finally, render the massive HTML block we just built into the Streamlit app
    st.markdown(profile_html, unsafe_allow_html=True)

    # --- Scorecard ---
    st.markdown('<span class="section-label">Scorecard</span>', unsafe_allow_html=True)
    
    # Start a new Card for the scorecard
    scorecard_html = f'<div class="card">'
    
    # Extract the total skill match percentage from Agent 2's output
    match_pct = scorecard.get("skill_match_percentage", 50)
    # Calculate SVG math to draw a dynamic semi-circle gauge (Donut chart)
    dash_offset = 125.66 * (1 - (match_pct / 100.0))
    # Color it green if >78, orange if >58, else red
    donut_color = "#22C55E" if match_pct >= 78 else ("#F59E0B" if match_pct >= 58 else "#EF4444")
    
    # Render the SVG Donut Gauge
    scorecard_html += (
        f'<div style="display:flex; justify-content:center; align-items:center; flex-direction:column; margin-bottom:2rem; padding-bottom:1.5rem; border-bottom:1px solid #F0EBE3;">'
        f'  <div style="position:relative; width:220px; height:110px; overflow:hidden;">'
        f'    <svg viewBox="0 0 100 50" style="width:100%; height:100%;">'
        f'      <!-- Background Track -->'
        f'      <path d="M 10 50 A 40 40 0 0 1 90 50" fill="none" stroke="#EDE7D9" stroke-width="11" stroke-linecap="round"/>'
        f'      <!-- Filled Track -->'
        f'      <path d="M 10 50 A 40 40 0 0 1 90 50" fill="none" stroke="{donut_color}" stroke-width="11" stroke-linecap="round"'
        f'            stroke-dasharray="125.66" stroke-dashoffset="{dash_offset}"'
        f'            style="transition: stroke-dashoffset 0.6s ease-out;"/>'
        f'    </svg>'
        f'    <!-- Center Text (Perfectly centered vertically and horizontally inside the container) -->'
        f'    <div style="position:absolute; top:75%; left:50%; transform:translate(-50%, -50%); text-align:center;">'
        f'      <span style="font-family:\'Lora\',serif; font-size:2.4rem; font-weight:700; color:#2C1A0E; line-height:1;">{match_pct}%</span>'
        f'      <div style="font-size:0.95rem; color:#7A6353; font-weight:600; text-transform:uppercase; letter-spacing:0.05em; margin-top:2px;">Skill Match</div>'
        f'    </div>'
        f'  </div>'
        f'</div>'
    )
    
    # Print the standout bullet point generated by the LLM
    highlight = scorecard.get("highlight_bullet", "")
    if highlight:
        scorecard_html += f'<div class="highlight-box">⭐ <strong>Your strongest point:</strong> {highlight}</div>'
        
    # Loop through the 5 axes of the scorecard (Technical, Leadership, etc.)
    scores_data = scorecard.get("scores", {})
    for ax in SCORECARD_AXES:
        # Extract the score and insight for this specific axis
        ax_data = scores_data.get(ax) or next(
            (v for k, v in scores_data.items() if ax.split(" ")[0].lower() in k.lower()), {}
        )
        sc      = int(ax_data.get("score", 50)) if isinstance(ax_data, dict) else 50
        insight = ax_data.get("insight", "")  if isinstance(ax_data, dict) else ""
        colour  = "#22C55E" if sc >= 78 else ("#F59E0B" if sc >= 58 else "#EF4444")
        insight_html = f'<div class="score-insight">{insight}</div>' if insight else ""
        
        # Render a horizontal progress bar for this axis
        scorecard_html += (
            f'<div class="score-wrap">'
            f'  <div class="score-label-row">'
            f'    <span class="score-label-text">{ax}</span>'
            f'    <span class="score-num" style="color:{colour}">{sc}'
            f'      <span style="font-size:0.7rem;color:#9CA3AF">/100</span>'
            f'    </span>'
            f'  </div>'
            f'  <div class="score-bar-bg">'
            f'    <div class="score-bar-fill" style="width:{sc}%; background:linear-gradient(90deg,{colour}88,{colour})"></div>'
            f'  </div>'
            f'  {insight_html}'
            f'</div>'
        )
        
    # Render the overall assessment paragraph
    overall = scorecard.get("overall_assessment", "")
    if overall:
        scorecard_html += f'<div style="border-top: 1px solid #E4DDD3; padding-top:1rem; margin-top:1.25rem; font-size:1.1rem; color:#2C1A0E; line-height:1.6;">'
        scorecard_html += f'  <strong>Overall Assessment:</strong> {overall}'
        scorecard_html += f'</div>'
        
    # Render the red flags (weaknesses) in red alert boxes
    red_flags = scorecard.get("red_flags", [])
    if red_flags:
        scorecard_html += f'<div style="margin-top:1.25rem;">'
        scorecard_html += f'  <div style="font-size:0.95rem; font-weight:700; color:#8B5E3C; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:0.6rem;">Areas to address:</div>'
        for rf in red_flags:
            scorecard_html += f'<div class="redflag-box">&#9888; {rf}</div>'
        scorecard_html += f'</div>'
        
    # --- Categorized Skill Gaps (RAG) ---
    must_learn = scorecard.get("must_learn_immediately", [])
    may_learn = scorecard.get("may_learn_future", [])
    if must_learn or may_learn:
        scorecard_html += f'<div style="border-top: 1px solid #E4DDD3; margin-top:1.25rem; padding-top:1.25rem;">'
        scorecard_html += f'  <div style="font-size:1.0rem; font-weight:700; color:#8B5E3C; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:0.8rem;">🎯 Skill Gap Analysis</div>'
        
        # Render high-priority missing skills in red tags
        if must_learn:
            scorecard_html += f'  <div style="margin-bottom:1rem;">'
            scorecard_html += f'    <div style="font-size:1.05rem; font-weight:600; color:#EF4444; margin-bottom:0.5rem;">⚠️ Must Learn Immediately:</div>'
            scorecard_html += "".join(f'<span class="tag" style="background:#FEF2F2; color:#991B1B !important; border:1px solid #FCA5A5; margin-right:6px; margin-bottom:6px; padding:4px 12px; font-size:0.95rem;">🔥 {skill}</span>' for skill in must_learn)
            scorecard_html += f'  </div>'
            
        # Render lower-priority missing skills in grey tags
        if may_learn:
            scorecard_html += f'  <div>'
            scorecard_html += f'    <div style="font-size:1.05rem; font-weight:600; color:#4B5563; margin-bottom:0.5rem;">⏳ Future Growth Skills:</div>'
            scorecard_html += "".join(f'<span class="tag" style="background:#F3F4F6; color:#1F2937 !important; border:1px solid #D1D5DB; margin-right:6px; margin-bottom:6px; padding:4px 12px; font-size:0.95rem;">💎 {skill}</span>' for skill in may_learn)
            scorecard_html += f'  </div>'
            
        scorecard_html += f'</div>'
        
    scorecard_html += f'</div>'
    # Render the entire scorecard Card to the screen
    st.markdown(scorecard_html, unsafe_allow_html=True)

    # --- Roadmap Visual Flowchart ---
    st.markdown(f'<span class="section-label">🗺 Your {_timeline} Learning Roadmap</span>', unsafe_allow_html=True)
    
    # Extract the JSON array from Agent 3
    if isinstance(roadmap, dict) and "phases" in roadmap:
        phases = roadmap.get("phases", [])
        final_project = roadmap.get("final_project", "")
        
        # Build an interactive vertical timeline flowchart using raw CSS
        flowchart_html = f'<div class="timeline-container">'
        for phase in phases:
            timeframe = phase.get("timeframe", "")
            title = phase.get("title", "")
            tasks = phase.get("tasks", [])
            
            flowchart_html += f'<div class="timeline-item">'
            flowchart_html += f'  <div class="timeline-marker"></div>' # The circle on the line
            flowchart_html += f'  <div class="timeline-content">'
            flowchart_html += f'    <div class="timeline-timeframe">{timeframe}</div>'
            flowchart_html += f'    <div class="timeline-title">{title}</div>'
            # Loop through tasks for this phase
            for task in tasks:
                flowchart_html += f'    <div class="timeline-task">{task}</div>'
            flowchart_html += f'  </div>'
            flowchart_html += f'</div>'
            
        # Render the final capstone project at the end of the timeline
        if final_project:
            flowchart_html += f'<div class="timeline-item">'
            flowchart_html += f'  <div class="timeline-marker" style="background:#22C55E; border-color:#DCFCE7;"></div>'
            flowchart_html += f'  <div class="timeline-content" style="border-left:4px solid #22C55E;">'
            flowchart_html += f'    <div class="timeline-timeframe" style="color:#166534;">Final Capstone</div>'
            flowchart_html += f'    <div class="timeline-title">Project Idea</div>'
            flowchart_html += f'    <div class="timeline-task" style="color:#14532D; font-weight:500;">{final_project}</div>'
            flowchart_html += f'  </div>'
            flowchart_html += f'</div>'
            
        flowchart_html += f'</div>'
        # Render the entire flowchart to the screen
        st.markdown(flowchart_html, unsafe_allow_html=True)
    else:
        # Fallback just in case the LLM failed to format it as JSON and gave us raw markdown text instead
        roadmap_text = roadmap if isinstance(roadmap, str) else "_No valid roadmap generated._"
        st.markdown(f'<div class="card" style="font-size:1.05rem; line-height:1.6; padding-top:1rem; padding-bottom:1rem;">\n\n{roadmap_text}\n\n</div>', unsafe_allow_html=True)

# ============================= RIGHT PANEL - Career Coach ====================
with col_right:
    # Header for the chat interface
    st.markdown('<span class="section-label">🤝 Career Coach</span>', unsafe_allow_html=True)
    st.caption(f"Personal advisor for {companies_label}")

    # Inject the very first 'greeting' message from the Coach if the chat is empty
    if not st.session_state.coach_init_done:
        role_mention = f"a {role_label} role at " if role_label else ""
        # Reference their real leadership experience to make the bot feel personalized
        leadership = profile.get("leadership", [])
        leadership_mention = f"Your **{leadership[0]}** is a standout — exactly what {companies_label} looks for. " if leadership else ""
        greeting = (
            f"Hi {name}! 👋 I've read your full profile. "
            f"{leadership_mention}"
            f"I can help you prep for interviews, walk through case frameworks, or sharpen your story for {role_mention}{companies_label}. "
            f"What would you like to work on?"
        )
        # Add the greeting to the session_state history list
        st.session_state.coach_history.append({"role": "assistant", "content": greeting})
        st.session_state.coach_init_done = True

    # Try to create a fixed-height scrolling container for the chat messages
    try:
        chat_box = st.container(height=420)
    except TypeError:
        # Fallback for older Streamlit versions that don't support the height parameter
        chat_box = st.container()

    # Loop through the entire chat history and render the bubbles
    with chat_box:
        for msg in st.session_state.coach_history:
            # Pick the brown bubble for user, and the beige bubble for the coach
            css_class = "user-bubble" if msg["role"] == "user" else "coach-bubble"
            st.markdown(f'<div class="{css_class}">{msg["content"]}</div>', unsafe_allow_html=True)

    # Create the text input box and send button at the bottom of the chat
    with st.form("coach_form", clear_on_submit=True):
        user_input = st.text_input(
            "coach_input", placeholder="Ask Career Coach anything...", label_visibility="collapsed",
        )
        # Submit button for the chat
        send_btn = st.form_submit_button("Send →", use_container_width=True)

    # If the user clicks Send and actually typed something
    if send_btn and user_input.strip():
        # Immediately append the user's message to the chat history
        st.session_state.coach_history.append({"role": "user", "content": user_input.strip()})
        # Show a loading spinner while the LLM generates a response
        with st.spinner("Career Coach is thinking..."):
            # Call Agent 4 (The Chat Coach), passing the entire conversation history and the candidate's profile
            reply = coach_obj.chat_coach(
                st.session_state.coach_history, user_input.strip(), profile, _companies, _roles
            )
        # Append the LLM's response to the chat history
        st.session_state.coach_history.append({"role": "assistant", "content": reply})
        # Force the entire Streamlit script to re-run from the top to immediately show the new messages on screen
        st.rerun()

# ---------------------------------------------------------------------------- #
# Footer
# ---------------------------------------------------------------------------- #
st.divider()
# Render a clean, tiny footer at the very bottom of the page
st.markdown(
    '<div style="text-align:center;color:#B8A898;font-size:0.76rem;padding-bottom:0.5rem;">'
    "SkillBridge &middot; Built for placement season &middot; Made with <3 by Abd"
    "</div>",
    unsafe_allow_html=True,
)
