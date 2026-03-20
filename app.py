import streamlit as st
import pandas as pd
import sqlite3
import os
from streamlit_option_menu import option_menu

# ══════════════════════════════════════════
# PAGE CONFIG
# ══════════════════════════════════════════
st.set_page_config(
    page_title="Lutuin · Filipino Food Recommender",
    page_icon="🍲",
    layout="wide",
    initial_sidebar_state="collapsed", 
)

# ══════════════════════════════════════════
# DESIGN SYSTEM — Warm Tropical Editorial
# ══════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,600;0,700;1,400;1,600&family=Outfit:wght@300;400;500;600&display=swap');

:root {
    --cream:      #fdf6ee;
    --sand:       #f0e4d0;
    --terracotta: #c4572a;
    --brick:      #9b3d1e;
    --saffron:    #e8943a;
    --goldenrod:  #c97d24;
    --forest:     #2d4a32;
    --ink:        #1e1410;
    --muted:      #7a6354;
    
    --dm-bg:      #0e1117;
    --dm-card:    #1e1e24;
    --dm-border:  #333333;
    --dm-text:    #fafafa;
    --dm-muted:   #a0a0a0;
}

html, body, [class*="css"] {
    font-family: 'Outfit', sans-serif !important;
}

body {
    background-color: var(--cream) !important;
    color: var(--ink) !important;
}

.block-container {
    padding-top: 0rem !important;
    padding-bottom: 2rem !important;
    max-width: 1400px !important;
}

/* ══════════════════════════════════════════
   IKO SPA STYLE NAVBAR
   ══════════════════════════════════════════ */
.iko-nav {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 18px 48px;
    background: linear-gradient(90deg, #1a1007 0%, #2a1a0e 60%, #1a1007 100%);
    border-bottom: 1px solid #c97d24;
    margin-bottom: 1.8rem;
    margin-left: -4rem;
    margin-right: -4rem;
    margin-top: -1rem;
}
.iko-brand {
    font-family: 'Cormorant Garamond', serif;
    font-size: 1.05rem;
    letter-spacing: 0.22em;
    text-transform: uppercase;
    color: #c97d24;
    font-weight: 600;
    white-space: nowrap;
}
.iko-links {
    display: flex;
    gap: 2.8rem;
    align-items: center;
}
.iko-link {
    font-family: 'Outfit', sans-serif;
    font-size: 0.7rem;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: rgba(240, 228, 208, 0.75);
    font-weight: 400;
    cursor: pointer;
    transition: color 0.2s;
    text-decoration: none;
}
.iko-link:hover { color: #c97d24; }
.iko-link.active { color: #c97d24; }

/* ── Hero ── */
.hero {
    background: linear-gradient(118deg, #9b3d1e 0%, #c4572a 45%, #e8943a 100%);
    border-radius: 22px;
    padding: 3.2rem 3rem 2.8rem;
    position: relative;
    overflow: hidden;
    margin-bottom: 0.25rem;
}
.hero::after {
    content: '';
    position: absolute;
    inset: 0;
    background: url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23ffffff' fill-opacity='0.04'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E");
}
.hero-eyebrow {
    font-size: 0.68rem; font-weight: 600; letter-spacing: 0.2em;
    text-transform: uppercase; color: rgba(255,255,255,0.6); margin-bottom: 0.6rem;
}
.hero-title {
    font-family: 'Cormorant Garamond', serif;
    font-size: 3.8rem; font-weight: 700; color: #fff;
    line-height: 1.05; margin: 0 0 0.5rem; letter-spacing: -0.01em;
}
.hero-title em { font-style: italic; color: #ffd59e; }
.hero-subtitle {
    font-size: 0.95rem; font-weight: 300;
    color: rgba(255,255,255,0.72); max-width: 520px;
    line-height: 1.6; margin-bottom: 1.4rem;
}
.hero-badges { display: flex; gap: 8px; flex-wrap: wrap; }
.hero-badge {
    background: rgba(255,255,255,0.15);
    border: 1px solid rgba(255,255,255,0.22);
    border-radius: 30px; color: #fff;
    font-size: 0.7rem; font-weight: 500;
    letter-spacing: 0.05em; padding: 5px 14px;
}
.hero-deco {
    position: absolute; right: 2.5rem; top: 50%;
    transform: translateY(-50%); font-size: 7rem;
    opacity: 0.12; line-height: 1;
    pointer-events: none; user-select: none;
}

/* ── Stat Strip ── */
.stat-tile {
    background: #fff; border: 1.5px solid var(--sand);
    border-radius: 14px; padding: 1rem 0.9rem 0.9rem;
    text-align: center; transition: all 0.18s ease; cursor: default;
}
.stat-tile:hover {
    border-color: var(--saffron);
    transform: translateY(-3px);
    box-shadow: 0 6px 20px rgba(30,20,16,0.10);
}
.stat-tile-icon { font-size: 1.3rem; line-height: 1; margin-bottom: 5px; }
.stat-tile-label {
    font-size: 0.63rem; font-weight: 600; letter-spacing: 0.1em;
    text-transform: uppercase; color: var(--muted); margin-bottom: 3px;
}
.stat-tile-value {
    font-family: 'Cormorant Garamond', serif;
    font-size: 1.65rem; font-weight: 700; color: var(--brick); line-height: 1;
}

/* ── Section Header ── */
.sec-head { display: flex; align-items: baseline; gap: 10px; margin: 0.5rem 0 1rem; }
.sec-head-title {
    font-family: 'Cormorant Garamond', serif;
    font-size: 1.9rem; font-weight: 700; color: var(--brick); line-height: 1;
}
.sec-head-count {
    font-size: 0.78rem; color: var(--muted); background: var(--sand);
    padding: 2px 10px; border-radius: 20px; font-weight: 500;
}

/* ── Table ── */
[data-testid="stDataFrame"] {
    border: 1.5px solid var(--sand) !important;
    border-radius: 14px !important;
    overflow: hidden !important;
    box-shadow: 0 2px 12px rgba(30,20,16,0.07) !important;
}

/* ── Recipe Inspector ── */
.recipe-inspector {
    background: #fff; border: 1.5px solid var(--sand);
    border-radius: 22px; overflow: hidden; margin-top: 0.5rem;
    box-shadow: 0 2px 12px rgba(30,20,16,0.07);
}
.recipe-inspector-header {
    background: linear-gradient(110deg, var(--brick) 0%, var(--terracotta) 100%);
    padding: 1.6rem 2rem 1.4rem;
}
.recipe-inspector-title {
    font-family: 'Cormorant Garamond', serif;
    font-size: 2rem; font-weight: 700; color: #fff;
    margin: 0 0 0.3rem; line-height: 1.15;
}
.recipe-inspector-meta {
    font-size: 0.78rem; color: rgba(255,255,255,0.65);
    letter-spacing: 0.03em; display: flex; gap: 14px; flex-wrap: wrap;
}
.tag-pill {
    display: inline-block; font-size: 0.71rem; font-weight: 600;
    padding: 4px 11px; border-radius: 20px;
    margin: 3px 3px 3px 0; letter-spacing: 0.04em;
}

/* ── Nutrient Progress Bars ── */
.macro-bar-card {
    background: var(--cream); border: 1.5px solid var(--sand);
    border-radius: 10px; padding: 0.85rem 1rem; margin-bottom: 7px;
}
.macro-bar-label {
    font-size: 0.76rem; font-weight: 600; color: var(--muted);
    text-transform: uppercase; letter-spacing: 0.06em;
    margin-bottom: 6px; display: flex; justify-content: space-between;
}
.macro-bar-label .val { color: var(--brick); }
.bar-bg {
    height: 5px; background: var(--sand);
    border-radius: 5px; overflow: hidden;
}
.bar-fill {
    height: 100%; border-radius: 5px;
    background: linear-gradient(90deg, var(--saffron), var(--terracotta));
}

/* ── Ingredient Box ── */
.ingredient-scroll {
    background: var(--cream); border: 1.5px solid var(--sand);
    border-radius: 12px; padding: 1rem;
    max-height: 220px; overflow-y: auto;
}
.ingredient-item {
    font-size: 0.85rem; padding: 5px 0;
    border-bottom: 1px dotted var(--sand);
    color: var(--ink); display: flex; align-items: center; gap: 8px;
}
.ingredient-item:last-child { border: none; }
.ingredient-dot {
    width: 6px; height: 6px; border-radius: 50%;
    background: var(--saffron); flex-shrink: 0;
}
.calorie-box {
    margin-top: 0.8rem; padding: 0.85rem 1rem;
    background: #fff8f2; border: 1.5px solid var(--sand);
    border-radius: 10px; font-size: 0.8rem; color: var(--muted);
}

/* ── Analytics ── */
.analytics-note {
    font-size: 0.78rem; color: var(--muted);
    background: var(--cream); border: 1px solid var(--sand);
    border-radius: 8px; padding: 7px 13px;
    margin-bottom: 1rem; display: inline-block;
}
.stTabs [data-baseweb="tab-list"] {
    background: var(--sand) !important; border-radius: 12px !important;
    padding: 5px !important; gap: 4px !important; border: none !important;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 8px !important; font-size: 0.8rem !important;
    font-weight: 500 !important; color: var(--brick) !important;
    padding: 7px 14px !important; border: none !important;
}
.stTabs [aria-selected="true"] {
    background: var(--terracotta) !important;
    color: #fff !important; font-weight: 600 !important;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: #fef9f4 !important;
    border-right: 1.5px solid var(--sand) !important;
}
[data-testid="stSidebar"] .stTextInput label,
[data-testid="stSidebar"] .stSelectbox label,
[data-testid="stSidebar"] .stSlider label,
[data-testid="stSidebar"] .stCheckbox label {
    font-size: 0.73rem !important; font-weight: 600 !important;
    color: var(--brick) !important; text-transform: uppercase !important;
    letter-spacing: 0.08em !important;
}
.sidebar-head {
    font-family: 'Cormorant Garamond', serif;
    font-size: 1.25rem; font-weight: 700; color: var(--brick);
    margin: 0.75rem 0 0.25rem;
}
.sidebar-hr {
    border: none; border-top: 1.5px dashed var(--sand); margin: 0.85rem 0;
}
[data-testid="stExpander"] {
    border: 1.5px solid var(--sand) !important;
    border-radius: 12px !important; background: #fff !important;
    margin-bottom: 6px !important;
}

/* ── Link Button ── */
.stLinkButton a {
    background: var(--terracotta) !important; color: #fff !important;
    border: none !important; border-radius: 8px !important;
    font-weight: 600 !important; font-size: 0.84rem !important;
}
.stLinkButton a:hover { background: var(--brick) !important; }

/* ── Empty State ── */
.empty-state { text-align: center; padding: 4rem 1rem 3rem; color: var(--muted); }
.empty-state .icon { font-size: 3.5rem; margin-bottom: 0.8rem; }
.empty-state .msg { font-size: 0.95rem; max-width: 340px; margin: 0 auto; line-height: 1.6; }

/* ── Footer ── */
.footer {
    text-align: center; padding: 1.8rem 0 0.5rem;
    font-size: 0.73rem; color: var(--muted); letter-spacing: 0.04em;
    border-top: 1.5px dashed var(--sand); margin-top: 2rem;
}

/* ── Dark Mode ── */
@media (prefers-color-scheme: dark) {
    body { background-color: var(--dm-bg) !important; color: var(--dm-text) !important;}
    .stat-tile { background: var(--dm-card); border-color: var(--dm-border); }
    .stat-tile-label { color: var(--dm-muted); }
    .stat-tile-value { color: var(--terracotta); }
    .sec-head-title { color: var(--terracotta); }
    .sec-head-count { background: var(--dm-border); color: var(--dm-text); }
    .recipe-inspector { background: var(--dm-card); border-color: var(--dm-border); }
    .macro-bar-card { background: var(--dm-bg); border-color: var(--dm-border); }
    .macro-bar-label { color: var(--dm-muted); }
    .macro-bar-label .val { color: var(--terracotta); }
    .bar-bg { background: var(--dm-border); }
    .ingredient-scroll { background: var(--dm-bg); border-color: var(--dm-border); }
    .ingredient-item { color: var(--dm-text); border-color: var(--dm-border); }
    .calorie-box { background: rgba(196, 87, 42, 0.1); border-color: var(--dm-border); color: var(--dm-text); }
    .analytics-note { background: var(--dm-card); border-color: var(--dm-border); color: var(--dm-muted); }
    [data-testid="stSidebar"] { background: var(--dm-bg) !important; border-color: var(--dm-border) !important;}
    [data-testid="stExpander"] { background: var(--dm-card) !important; border-color: var(--dm-border) !important;}
    .empty-state { color: var(--dm-muted); }
}
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════
# NUTRIENT COLUMNS
# ══════════════════════════════════════════
MACRO_COLS = ["Protein_g","Fat_g","Saturated_Fat_g","Trans_Fat_g","Carbohydrates_g","Sugar_g","Fiber_g"]
MICRO_COLS = ["Sodium_mg","Potassium_mg","Cholesterol_mg","Vitamin_A_IU","Vitamin_C_mg","Calcium_mg","Iron_mg"]
ALL_NUTRIENT_COLS = MACRO_COLS + MICRO_COLS

# ══════════════════════════════════════════
# DATA LOADER
# ══════════════════════════════════════════
@st.cache_data
def load_data() -> pd.DataFrame:
    db_path = "filipino_food_warehouse.db"
    if not os.path.exists(db_path):
        st.error("⚠️  Database not found. Run `etl_pipeline.py` first.")
        st.stop()
    conn   = sqlite3.connect(db_path)
    tables = pd.read_sql_query("SELECT name FROM sqlite_master WHERE type='table'", conn)["name"].tolist()
    frames = []
    for tbl in ["recipes", "scraped_recipes"]:
        if tbl in tables:
            frames.append(pd.read_sql_query(f"SELECT * FROM {tbl}", conn))
    conn.close()
    if not frames:
        st.error("No recipe tables found in the database.")
        st.stop()
    df = pd.concat(frames, ignore_index=True).drop_duplicates(subset=["Recipe_ID"])
    defaults = {
        "Vegetarian":False,"Is_Quick_Meal":False,"Is_High_Protein":False,
        "Is_Low_Carb":False,"Is_Low_Fat":False,"Is_Low_Sodium":False,
        "Is_High_Fiber":False,"Protein_Tier":"Unknown","Servings":4,
        "Source_URL":"","Ingredient_Count":0,
    }
    for col, val in defaults.items():
        if col not in df.columns: df[col] = val
    for col in ALL_NUTRIENT_COLS:
        if col not in df.columns: df[col] = 0.0
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    df["Ingredient_Count"] = df["Ingredients"].str.split(",").apply(len)
    df["Prep_Time_Mins"]   = pd.to_numeric(df["Prep_Time_Mins"], errors="coerce").fillna(45).astype(int)
    safe_servings = df["Servings"].apply(lambda x: x if pd.notna(x) and x > 0 else 1)
    df["Calories_kcal"] = ((df["Protein_g"]*4 + df["Carbohydrates_g"]*4 + df["Fat_g"]*9) / safe_servings).round(0)
    return df

df = load_data()

# ══════════════════════════════════════════
# IKO SPA NAVBAR + option_menu for routing
# ══════════════════════════════════════════
st.markdown("""
<div class="iko-nav">
    <div class="iko-brand">food4foodrecom4panlasangpinoy</div>
    <div class="iko-links">
        <span class="iko-link">Home</span>
        <span class="iko-link">Recommender</span>
        <span class="iko-link">Food Trends</span>
    </div>
</div>
""", unsafe_allow_html=True)

selected_page = option_menu(
    menu_title=None,
    options=["Home", "Recommender", "Food Trends"],
    icons=["house", "search", "bar-chart"],
    orientation="horizontal",
    styles={
        "container": {"padding": "0!important", "background-color": "transparent", "margin-bottom": "1rem"},
        "icon": {"color": "#c4572a", "font-size": "13px"},
        "nav-link": {
            "font-size": "0.7rem",
            "text-transform": "uppercase",
            "letter-spacing": "0.15em",
            "color": "#7a6354",
            "font-family": "Outfit",
            "font-weight": "500",
        },
        "nav-link-selected": {"background-color": "#9b3d1e", "color": "white"},
    }
)

# ══════════════════════════════════════════
# PAGE 1: HOME
# ══════════════════════════════════════════
if selected_page == "Home":
    st.markdown(f"""
    <div class="hero">
        <div class="hero-deco">🍲</div>
        <div class="hero-eyebrow">🇵🇭 Panlasang Pinoy · Data-Powered</div>
        <div class="hero-title">Lutuin.<br><em>Find your perfect</em><br>Filipino meal.</div>
        <div class="hero-subtitle">
            Filter by the ingredients you have on hand, your available time,
            and precise macro targets — then explore every detail of each dish.
        </div>
        <div class="hero-badges">
            <span class="hero-badge">🍽️ {len(df):,} Recipes</span>
            <span class="hero-badge">📂 {df["Dish_Type"].nunique()} Categories</span>
            <span class="hero-badge">⚡ Live Filtering</span>
            <span class="hero-badge">🧬 Full Nutrient Breakdown</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    stats = [
        ("🍽️","Recipes",        f"{len(df):,}"),
        ("📂","Categories",     str(df["Dish_Type"].nunique())),
        ("⏱️","Avg Prep",       f"{int(df['Prep_Time_Mins'].mean())} min"),
        ("🥩","Avg Protein",    f"{df['Protein_g'].mean():.1f}g"),
        ("🍚","Avg Carbs",      f"{df['Carbohydrates_g'].mean():.1f}g"),
        ("🔥","Avg kcal/Serve", f"{df['Calories_kcal'].mean():.0f} kcal"),
    ]
    cols = st.columns(6)
    for col, (icon, label, value) in zip(cols, stats):
        with col:
            st.markdown(f"""
            <div class="stat-tile">
                <div class="stat-tile-icon">{icon}</div>
                <div class="stat-tile-label">{label}</div>
                <div class="stat-tile-value">{value}</div>
            </div>
            """, unsafe_allow_html=True)

# ══════════════════════════════════════════
# PAGE 2: RECOMMENDER
# ══════════════════════════════════════════
elif selected_page == "Recommender":
    sb = st.sidebar
    sb.markdown("""
    <div style="padding:1.2rem 0 0.6rem;text-align:center">
        <div style="font-family:'Cormorant Garamond',serif;font-size:1.6rem;font-weight:700;color:#9b3d1e">
            🔎 Filter Recipes
        </div>
        <div style="font-size:0.73rem;color:#7a6354;margin-top:4px">Refine by ingredients, time & macros</div>
    </div>
    <hr class="sidebar-hr">
    """, unsafe_allow_html=True)

    search_ingredient = sb.text_input("🧺 Ingredients on hand", placeholder="e.g. chicken, garlic, soy sauce…")

    sb.markdown('<div class="sidebar-head">Browse</div>', unsafe_allow_html=True)
    dish_types    = ["All"] + sorted(df["Dish_Type"].dropna().unique().tolist())
    selected_type = sb.selectbox("Dish category", dish_types)
    sort_by       = sb.selectbox("Sort results by", [
        "🥩 Protein — High to Low",
        "⏱️ Prep Time — Fastest First",
        "🔥 Calories — Low to High",
        "🍚 Carbs — Low to High",
        "🧈 Fat — Low to High",
        "🔤 Name — A to Z",
    ])

    sb.markdown('<hr class="sidebar-hr"><div class="sidebar-head">Targets</div>', unsafe_allow_html=True)
    max_time = sb.slider("⏱️ Max prep time (mins)", 10, 180, 90, step=5)

    with sb.expander("🥩 Macro Targets", expanded=True):
        prot_min  = int(df["Protein_g"].min());       prot_max  = max(int(df["Protein_g"].max()), prot_min+1)
        protein_range = st.slider("Protein (g)",       prot_min, prot_max, (prot_min, prot_max))
        carb_min  = int(df["Carbohydrates_g"].min()); carb_max  = max(int(df["Carbohydrates_g"].max()), carb_min+1)
        carb_range    = st.slider("Carbs (g)",         carb_min, carb_max, (carb_min, carb_max))
        fat_min   = int(df["Fat_g"].min());            fat_max   = max(int(df["Fat_g"].max()), fat_min+1)
        fat_range     = st.slider("Fat (g)",           fat_min,  fat_max,  (fat_min, fat_max))
        cal_min   = int(df["Calories_kcal"].min());    cal_max   = max(int(df["Calories_kcal"].max()), cal_min+1)
        cal_range     = st.slider("Calories (kcal)",   cal_min,  cal_max,  (cal_min, cal_max))

    with sb.expander("🧂 Micronutrients", expanded=False):
        sod_min  = int(df["Sodium_mg"].min());      sod_max  = max(int(df["Sodium_mg"].max()), sod_min+1)
        sodium_range  = st.slider("Sodium (mg)",    sod_min,  sod_max,  (sod_min, sod_max))
        fib_min  = int(df["Fiber_g"].min());        fib_max  = max(int(df["Fiber_g"].max()), fib_min+1)
        fiber_range   = st.slider("Fiber (g)",      fib_min,  fib_max,  (fib_min, fib_max))
        chol_min = int(df["Cholesterol_mg"].min()); chol_max = max(int(df["Cholesterol_mg"].max()), chol_min+1)
        chol_range    = st.slider("Cholesterol (mg)", chol_min, chol_max, (chol_min, chol_max))

    with sb.expander("🧺 Ingredient Count", expanded=False):
        ing_min  = int(df["Ingredient_Count"].min()); ing_max = max(int(df["Ingredient_Count"].max()), ing_min+1)
        ing_range = st.slider("# of ingredients", ing_min, ing_max, (ing_min, ing_max))

    sb.markdown('<hr class="sidebar-hr"><div class="sidebar-head">Dietary Tags</div>', unsafe_allow_html=True)
    t1, t2 = sb.columns(2)
    with t1:
        quick_only        = st.checkbox("⏳ ≤30 min")
        high_protein_only = st.checkbox("🥩 High Protein")
        low_carb_only     = st.checkbox("🥖 Low Carb")
        vegetarian_only   = st.checkbox("🌱 Vegetarian")
    with t2:
        low_fat_only    = st.checkbox("🧈 Low Fat")
        low_sodium_only = st.checkbox("🧂 Low Sodium")
        high_fiber_only = st.checkbox("🥦 High Fiber")

    filtered = df.copy()
    filtered = filtered[
        (filtered["Prep_Time_Mins"]   <= max_time) &
        (filtered["Protein_g"]        >= protein_range[0]) & (filtered["Protein_g"]        <= protein_range[1]) &
        (filtered["Carbohydrates_g"]  >= carb_range[0])    & (filtered["Carbohydrates_g"]  <= carb_range[1]) &
        (filtered["Fat_g"]            >= fat_range[0])     & (filtered["Fat_g"]            <= fat_range[1]) &
        (filtered["Calories_kcal"]    >= cal_range[0])     & (filtered["Calories_kcal"]    <= cal_range[1]) &
        (filtered["Sodium_mg"]        >= sodium_range[0])  & (filtered["Sodium_mg"]        <= sodium_range[1]) &
        (filtered["Fiber_g"]          >= fiber_range[0])   & (filtered["Fiber_g"]          <= fiber_range[1]) &
        (filtered["Cholesterol_mg"]   >= chol_range[0])    & (filtered["Cholesterol_mg"]   <= chol_range[1]) &
        (filtered["Ingredient_Count"] >= ing_range[0])     & (filtered["Ingredient_Count"] <= ing_range[1])
    ]
    if selected_type    != "All": filtered = filtered[filtered["Dish_Type"]       == selected_type]
    if quick_only:                filtered = filtered[filtered["Is_Quick_Meal"]   == True]
    if high_protein_only:         filtered = filtered[filtered["Is_High_Protein"] == True]
    if low_carb_only:             filtered = filtered[filtered["Is_Low_Carb"]     == True]
    if low_fat_only:              filtered = filtered[filtered["Is_Low_Fat"]      == True]
    if low_sodium_only:           filtered = filtered[filtered["Is_Low_Sodium"]   == True]
    if high_fiber_only:           filtered = filtered[filtered["Is_High_Fiber"]   == True]
    if vegetarian_only:           filtered = filtered[filtered["Vegetarian"]      == True]
    if search_ingredient:
        filtered = filtered[filtered["Ingredients"].str.contains(search_ingredient, case=False, na=False)]

    sort_map = {
        "🥩 Protein — High to Low":    ("Protein_g",       False),
        "⏱️ Prep Time — Fastest First": ("Prep_Time_Mins",  True),
        "🔥 Calories — Low to High":    ("Calories_kcal",   True),
        "🍚 Carbs — Low to High":       ("Carbohydrates_g", True),
        "🧈 Fat — Low to High":         ("Fat_g",           True),
        "🔤 Name — A to Z":             ("Title",           True),
    }
    sc, sa = sort_map[sort_by]
    filtered = filtered.sort_values(sc, ascending=sa)

    st.markdown(f"""
    <div class="sec-head">
        <span class="sec-head-title">✨ Recommended Meals</span>
        <span class="sec-head-count">{len(filtered)} found</span>
    </div>
    """, unsafe_allow_html=True)

    if filtered.empty:
        st.markdown("""
        <div class="empty-state">
            <div class="icon">🍽️</div>
            <div class="msg">No recipes match your current filters.
            Try widening the macro sliders, removing a dietary tag,
            or clearing the ingredient search.</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        disp = ["Title","Dish_Type","Prep_Time_Mins","Calories_kcal","Protein_g",
                "Carbohydrates_g","Fat_g","Sodium_mg","Fiber_g","Ingredient_Count","Servings"]
        disp = [c for c in disp if c in filtered.columns]
        st.dataframe(
            filtered[disp].reset_index(drop=True),
            use_container_width=True,
            column_config={
                "Title":            st.column_config.TextColumn("Recipe", width="large"),
                "Dish_Type":        st.column_config.TextColumn("Category"),
                "Prep_Time_Mins":   st.column_config.ProgressColumn("Prep", format="%d min",
                                        min_value=0, max_value=int(df["Prep_Time_Mins"].max())),
                "Calories_kcal":    st.column_config.NumberColumn("kcal/Serve",  format="%.0f"),
                "Protein_g":        st.column_config.NumberColumn("Protein",     format="%.1f g"),
                "Carbohydrates_g":  st.column_config.NumberColumn("Carbs",       format="%.1f g"),
                "Fat_g":            st.column_config.NumberColumn("Fat",         format="%.1f g"),
                "Sodium_mg":        st.column_config.NumberColumn("Sodium",      format="%.0f mg"),
                "Fiber_g":          st.column_config.NumberColumn("Fiber",       format="%.1f g"),
                "Ingredient_Count": st.column_config.NumberColumn("Ingr.",       width="small"),
                "Servings":         st.column_config.NumberColumn("Serves",      format="%d"),
            },
            height=330,
        )

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div class="sec-head"><span class="sec-head-title">🔍 Recipe Deep Dive</span></div>', unsafe_allow_html=True)

        selected_title = st.selectbox("Select recipe", filtered["Title"].tolist(), label_visibility="collapsed")
        row = filtered[filtered["Title"] == selected_title].iloc[0]
        safe_serv = row.get("Servings", 4) if row.get("Servings", 4) > 0 else 1

        TAG_CFG = {
            "Is_Quick_Meal":   ("⏳ Quick",       "#fff3cd","#856404"),
            "Is_High_Protein": ("🥩 High Protein", "#ffe0dc","#9b3d1e"),
            "Is_Low_Carb":     ("🥖 Low Carb",     "#d4edda","#155724"),
            "Is_Low_Fat":      ("🧈 Low Fat",       "#cce5ff","#004085"),
            "Is_Low_Sodium":   ("🧂 Low Sodium",    "#e8d8f0","#4a1d6e"),
            "Is_High_Fiber":   ("🥦 High Fiber",    "#d6efdc","#0d4416"),
            "Vegetarian":      ("🌱 Vegetarian",    "#dff0d8","#2d6a30"),
        }
        tags_html = "".join(
            f'<span class="tag-pill" style="background:{bg};color:{fg}">{lbl}</span>'
            for key,(lbl,bg,fg) in TAG_CFG.items() if row.get(key, False)
        ) or '<span style="font-size:0.8rem;color:#bbb">No special dietary tags</span>'

        st.markdown(f"""
        <div class="recipe-inspector">
            <div class="recipe-inspector-header">
                <div class="recipe-inspector-title">{selected_title}</div>
                <div class="recipe-inspector-meta">
                    <span>🍽️ {row.get('Dish_Type','—')}</span>
                    <span>⏱️ {int(row['Prep_Time_Mins'])} mins</span>
                    <span>👥 Serves {int(row.get('Servings',4))}</span>
                    <span>🧺 {int(row.get('Ingredient_Count',0))} ingredients</span>
                    <span>🔥 ~{row['Calories_kcal']:.0f} kcal / serving</span>
                </div>
            </div>
            <div style="padding:1.2rem 2rem 1rem">{tags_html}</div>
        </div>
        """, unsafe_allow_html=True)

        col_mac, col_mic, col_ing = st.columns([1, 1, 1.4])

        def bar_card(label, value, unit, max_val, decimals=1):
            pct = min(value / max_val * 100, 100) if max_val > 0 else 0
            fmt = f"{value:.{decimals}f}"
            return f"""
            <div class="macro-bar-card">
                <div class="macro-bar-label">
                    <span>{label}</span><span class="val">{fmt} {unit}</span>
                </div>
                <div class="bar-bg"><div class="bar-fill" style="width:{pct:.1f}%"></div></div>
            </div>"""

        with col_mac:
            st.markdown("#### 📊 Macronutrients (Per Serving)")
            st.markdown(
                bar_card("Protein",       row["Protein_g"],            "g", df["Protein_g"].max()) +
                bar_card("Carbohydrates", row["Carbohydrates_g"],       "g", df["Carbohydrates_g"].max()) +
                bar_card("Fat",           row["Fat_g"],                 "g", df["Fat_g"].max()) +
                bar_card("Saturated Fat", row.get("Saturated_Fat_g",0), "g", df["Fat_g"].max()) +
                bar_card("Sugar",         row.get("Sugar_g",0),         "g", max(df["Sugar_g"].max(),1)) +
                bar_card("Fiber",         row.get("Fiber_g",0),         "g", max(df["Fiber_g"].max(),1)) +
                bar_card("Trans Fat",     row.get("Trans_Fat_g",0),     "g", max(df.get("Trans_Fat_g",pd.Series([1])).max(),1)),
                unsafe_allow_html=True
            )

        with col_mic:
            st.markdown("#### 🧬 Micronutrients (Per Serving)")
            st.markdown(
                bar_card("Sodium",      row.get("Sodium_mg",0),      "mg", max(df["Sodium_mg"].max(),1),      0) +
                bar_card("Potassium",   row.get("Potassium_mg",0),   "mg", max(df["Potassium_mg"].max(),1),   0) +
                bar_card("Cholesterol", row.get("Cholesterol_mg",0), "mg", max(df["Cholesterol_mg"].max(),1), 0) +
                bar_card("Vitamin A",   row.get("Vitamin_A_IU",0),   "IU", max(df["Vitamin_A_IU"].max(),1),   0) +
                bar_card("Vitamin C",   row.get("Vitamin_C_mg",0),   "mg", max(df["Vitamin_C_mg"].max(),1),   1) +
                bar_card("Calcium",     row.get("Calcium_mg",0),     "mg", max(df["Calcium_mg"].max(),1),     0) +
                bar_card("Iron",        row.get("Iron_mg",0),        "mg", max(df["Iron_mg"].max(),1),        1),
                unsafe_allow_html=True
            )

        with col_ing:
            st.markdown("#### 🧺 Ingredients")
            ings = [i.strip().capitalize() for i in row["Ingredients"].split(",") if i.strip()]
            ings_html = "".join(
                f'<div class="ingredient-item"><div class="ingredient-dot"></div>{ing}</div>'
                for ing in ings
            )
            st.markdown(f'<div class="ingredient-scroll">{ings_html}</div>', unsafe_allow_html=True)
            st.markdown(f"""
            <div class="calorie-box">
                <strong style="color:#9b3d1e">Calorie Estimate (Per Serving)</strong><br>
                ({row['Protein_g']:.1f}g x 4) + ({row['Carbohydrates_g']:.1f}g x 4) + ({row['Fat_g']:.1f}g x 9) / {safe_serv} Servings
                = <strong style="color:#c4572a">~{row['Calories_kcal']:.0f} kcal / serving</strong>
            </div>
            """, unsafe_allow_html=True)
            if row.get("Source_URL"):
                st.markdown("<br>", unsafe_allow_html=True)
                st.link_button("📖 Full Cooking Instructions ↗", row["Source_URL"])

# ══════════════════════════════════════════
# PAGE 3: FOOD TRENDS
# ══════════════════════════════════════════
elif selected_page == "Food Trends":
    st.markdown('<div class="sec-head"><span class="sec-head-title">📊 Database Analytics</span></div>', unsafe_allow_html=True)

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "🥩 Protein by Category",
        "⚖️ Macro Balance",
        "⏱️ Prep Time",
        "🔥 Calorie Profile",
        "🛒 Top Ingredients",
        "📈 Nutrient Heatmap",
    ])

    with tab1:
        st.markdown('<span class="analytics-note">Average protein per serving — sorted highest to lowest</span>', unsafe_allow_html=True)
        avg_p = df.groupby("Dish_Type")["Protein_g"].mean().sort_values(ascending=False).reset_index()
        st.bar_chart(avg_p.set_index("Dish_Type"), color="#c4572a", use_container_width=True)
        st.caption(f"**{avg_p.iloc[0]['Dish_Type']}** leads with **{avg_p.iloc[0]['Protein_g']:.1f}g** avg protein per serving.")

    with tab2:
        st.markdown('<span class="analytics-note">Average macros across all dish categories</span>', unsafe_allow_html=True)
        macro_avg = df.groupby("Dish_Type")[["Protein_g","Carbohydrates_g","Fat_g"]].mean().round(1)
        macro_avg.columns = ["Protein (g)","Carbs (g)","Fat (g)"]
        st.bar_chart(macro_avg, use_container_width=True)

    with tab3:
        st.markdown('<span class="analytics-note">How long do Filipino recipes actually take?</span>', unsafe_allow_html=True)
        bins = pd.cut(df["Prep_Time_Mins"],bins=[0,20,30,45,60,90,999],labels=["<20","20-30","31-45","46-60","61-90","90+"])
        dist = bins.value_counts().sort_index().reset_index()
        dist.columns = ["Prep Time (mins)","Count"]
        st.bar_chart(dist.set_index("Prep Time (mins)"), color="#e8943a", use_container_width=True)
        quick_pct = (df["Prep_Time_Mins"] <= 30).mean() * 100
        st.caption(f"**{quick_pct:.0f}%** of recipes can be made in **30 minutes or less**.")

    with tab4:
        st.markdown('<span class="analytics-note">Estimated calories per serving by category</span>', unsafe_allow_html=True)
        avg_cal = df.groupby("Dish_Type")["Calories_kcal"].mean().sort_values(ascending=False).reset_index()
        avg_cal.columns = ["Category","Avg Calories (kcal)"]
        st.bar_chart(avg_cal.set_index("Category"), color="#9b3d1e", use_container_width=True)
        c1i, c2i = st.columns(2)
        c1i.metric("Highest-calorie category", avg_cal.iloc[0]["Category"],  f"{avg_cal.iloc[0]['Avg Calories (kcal)']:.0f} kcal avg")
        c2i.metric("Lowest-calorie category",  avg_cal.iloc[-1]["Category"], f"{avg_cal.iloc[-1]['Avg Calories (kcal)']:.0f} kcal avg")

    with tab5:
        st.markdown('<span class="analytics-note">Top 15 most-used ingredients across all recipes</span>', unsafe_allow_html=True)
        all_ings = df["Ingredients"].dropna().str.split(",").explode().str.strip().str.title()
        top_ings = all_ings[all_ings != ""].value_counts().head(15).reset_index()
        top_ings.columns = ["Ingredient","Count"]
        st.bar_chart(top_ings.set_index("Ingredient"), color="#2d4a32", use_container_width=True)
        st.caption(f"**{top_ings.iloc[0]['Ingredient']}** appears in **{top_ings.iloc[0]['Count']}** recipes.")

    with tab6:
        st.markdown('<span class="analytics-note">Min-max normalized nutrient levels by category · 0 = lowest, 1 = highest</span>', unsafe_allow_html=True)
        heat_cols = ["Protein_g","Carbohydrates_g","Fat_g","Fiber_g","Sodium_mg","Calories_kcal"]
        heat_df   = df.groupby("Dish_Type")[heat_cols].mean()
        heat_norm = (heat_df - heat_df.min()) / (heat_df.max() - heat_df.min() + 1e-9)
        heat_norm.columns = ["Protein","Carbs","Fat","Fiber","Sodium","Calories"]
        st.dataframe(
            heat_norm.reset_index(),
            use_container_width=True,
            hide_index=True,
            column_config={
                "Dish_Type": st.column_config.TextColumn("Category"),
                "Protein":   st.column_config.ProgressColumn("Protein",  min_value=0, max_value=1, format="%.2f"),
                "Carbs":     st.column_config.ProgressColumn("Carbs",    min_value=0, max_value=1, format="%.2f"),
                "Fat":       st.column_config.ProgressColumn("Fat",      min_value=0, max_value=1, format="%.2f"),
                "Fiber":     st.column_config.ProgressColumn("Fiber",    min_value=0, max_value=1, format="%.2f"),
                "Sodium":    st.column_config.ProgressColumn("Sodium",   min_value=0, max_value=1, format="%.2f"),
                "Calories":  st.column_config.ProgressColumn("Calories", min_value=0, max_value=1, format="%.2f"),
            }
        )

# ══════════════════════════════════════════
# FOOTER
# ══════════════════════════════════════════
st.markdown("""
<div class="footer">
    🇵🇭 Data sourced from <strong>Panlasang Pinoy</strong> via web scraping &nbsp;·&nbsp;
    Pipeline built with <strong>Python · Pandas · SQLite</strong> &nbsp;·&nbsp;
    <em>Kain na! 🍽️</em><br><br>
    <strong>Created by Group 1:</strong> Mikael Vladimir Neri ~ Don Jasper Deodora ~ Kimberly Yu<br>
    <em>&lt; ITE 398 : Computer Science Elective 3 - Data Engineering &gt;</em>
</div>
""", unsafe_allow_html=True)
