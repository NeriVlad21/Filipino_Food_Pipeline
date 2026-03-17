import requests
from bs4 import BeautifulSoup
import pandas as pd
import sqlite3
import time
import logging
import hashlib
import sys
from datetime import datetime

# ==========================================
# LOGGING SETUP
# ==========================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("etl_pipeline.log", encoding="utf-8"),
        logging.StreamHandler(stream=open(
            sys.stdout.fileno(), mode='w', encoding='utf-8', closefd=False
        ))
    ]
)
log = logging.getLogger(__name__)

# ==========================================
# CONFIG
# ==========================================
DB_PATH              = "filipino_food_warehouse.db"
CSV_PATH             = "filipino_recipes_clean.csv"
REQUEST_DELAY        = 1.5
RECIPES_PER_CATEGORY = 10 # Increased to pull 100 total recipes

SCRAPE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

DISH_CATEGORIES = {
    "Adobo":     "https://panlasangpinoy.com/categories/recipes/adobo-recipes/",
    "Sinigang":  "https://panlasangpinoy.com/categories/recipes/sinigang-recipes/",
    "Chicken":   "https://panlasangpinoy.com/categories/recipes/chicken-recipes/",
    "Pork":      "https://panlasangpinoy.com/categories/recipes/pork-recipes/",
    "Beef":      "https://panlasangpinoy.com/categories/recipes/beef-recipes/",
    "Noodles":   "https://panlasangpinoy.com/categories/recipes/noodle-recipes/",
    "Rice":      "https://panlasangpinoy.com/categories/recipes/rice-recipes/",
    "Seafood":   "https://panlasangpinoy.com/categories/recipes/fish-recipes-recipes/",
    "Vegetable": "https://panlasangpinoy.com/categories/recipes/vegetable-recipes/",
    "Ginataan":  "https://panlasangpinoy.com/categories/recipes/ginataan-recipes/",
}

# ==========================================
# WPRM CSS SELECTORS — Ingredients & timing
# ==========================================
WPRM_INGREDIENT_NAME   = ".wprm-recipe-ingredient-name"
WPRM_INGREDIENT_AMOUNT = ".wprm-recipe-ingredient-amount"
WPRM_INGREDIENT_UNIT   = ".wprm-recipe-ingredient-unit"
WPRM_TOTAL_TIME        = ".wprm-recipe-total_time-container .wprm-recipe-time"
WPRM_PREP_TIME         = ".wprm-recipe-prep_time-container .wprm-recipe-time"
WPRM_COOK_TIME         = ".wprm-recipe-cook_time-container .wprm-recipe-time"
WPRM_SERVINGS          = ".wprm-recipe-servings"
WPRM_COURSE            = ".wprm-recipe-course-container"

# ==========================================
# WPRM NUTRITION SELECTORS (No Kcal)
# ==========================================
WPRM_NUTRITION_CONTAINER  = ".wprm-nutrition-label-container"
WPRM_NUTRIENT_VALUE_CLASS = "wprm-nutrition-label-text-nutrition-value"

WPRM_NUTRIENT_MAP = {
    "Protein_g":           "protein",
    "Fat_g":               "fat",
    "Saturated_Fat_g":     "saturatedfat",
    "Trans_Fat_g":         "transfat",
    "Carbohydrates_g":     "carbohydrates",
    "Sugar_g":             "sugar",
    "Fiber_g":             "fiber",
    "Sodium_mg":           "sodium",
    "Potassium_mg":        "potassium",
    "Cholesterol_mg":      "cholesterol",
    "Vitamin_A_IU":        "vitamin_a",
    "Vitamin_C_mg":        "vitamin_c",
    "Calcium_mg":          "calcium",
    "Iron_mg":             "iron",
}

ALL_NUTRIENT_COLS = list(WPRM_NUTRIENT_MAP.keys())

# ==========================================
# NUTRITION SCRAPER
# ==========================================
def scrape_wprm_nutrition(page: BeautifulSoup) -> dict:
    result = {col: 0.0 for col in ALL_NUTRIENT_COLS}
    container = page.select_one(WPRM_NUTRITION_CONTAINER)
    if not container:
        log.debug("    No WPRM nutrition block on this page.")
        return result

    for field, wprm_suffix in WPRM_NUTRIENT_MAP.items():
        selector = f"[class*='wprm-nutrition-label-text-nutrition-container-{wprm_suffix}']"
        block = container.select_one(selector)
        if not block:
            continue
        val_tag = block.select_one(f".{WPRM_NUTRIENT_VALUE_CLASS}")
        if val_tag:
            result[field] = _safe_float(val_tag.get_text(strip=True))

    log.info(
        f"    Nutrition scraped: "
        f"P:{result['Protein_g']}g  F:{result['Fat_g']}g  "
        f"C:{result['Carbohydrates_g']}g  Na:{result['Sodium_mg']}mg  "
        f"Fiber:{result['Fiber_g']}g"
    )
    return result

def _safe_float(val) -> float:
    try:
        return float(str(val).strip().replace(",", ""))
    except (ValueError, TypeError):
        return 0.0

def _safe_int(val) -> int | None:
    try:
        return int(str(val).strip())
    except (ValueError, TypeError):
        return None

# ==========================================
# PHASE 1: EXTRACT
# ==========================================
def extract(categories: dict, recipes_per_cat: int = RECIPES_PER_CATEGORY) -> list[dict]:
    log.info("=" * 55)
    log.info("PHASE 1 - EXTRACT: Scraping Panlasang Pinoy...")
    log.info("=" * 55)

    all_recipes = []
    for dish_label, category_url in categories.items():
        log.info(f"\n  [{dish_label}] {category_url}")
        links = _get_links_from_category(category_url, recipes_per_cat)
        if not links:
            log.warning(f"  [{dish_label}] No links found, skipping.")
            continue

        for i, link in enumerate(links, 1):
            log.info(f"    [{i}/{len(links)}] {link}")
            recipe = _scrape_recipe_page(link, dish_label)
            if recipe:
                all_recipes.append(recipe)
                log.info(
                    f"      OK - '{recipe['Title']}' | "
                    f"{recipe['Prep_Time_Mins']}mins | "
                    f"Protein: {recipe['Protein_g']}g"
                )
            else:
                log.warning(f"      SKIP")
            time.sleep(REQUEST_DELAY)

    log.info(f"\nExtract complete - {len(all_recipes)} raw records.\n")
    return all_recipes

def _get_links_from_category(url: str, max_links: int) -> list[str]:
    try:
        response = requests.get(url, headers=SCRAPE_HEADERS, timeout=10)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        log.error(f"    Category page failed: {e}")
        return []

    soup  = BeautifulSoup(response.text, "html.parser")
    links = []
    seen  = set()

    for h2 in soup.find_all("h2"):
        a = h2.find("a", href=True)
        if not a:
            continue
        href = a["href"]
        if (
            href.startswith("https://panlasangpinoy.com/")
            and href not in seen
            and "/categories/" not in href
            and "/page/"       not in href
            and "/quick-guide" not in href
            and "/about"       not in href
        ):
            seen.add(href)
            links.append(href)
        if len(links) >= max_links:
            break
    return links

def _scrape_recipe_page(url: str, dish_label: str) -> dict | None:
    try:
        res = requests.get(url, headers=SCRAPE_HEADERS, timeout=10)
        res.raise_for_status()
    except requests.exceptions.RequestException as e:
        log.warning(f"    Fetch failed: {e}")
        return None

    page = BeautifulSoup(res.text, "html.parser")
    h1 = page.find("h1")
    if not h1:
        return None
    title = h1.get_text(strip=True)

    ingredients = _extract_wprm_ingredients(page)
    if not ingredients:
        ingredients = _extract_fallback_ingredients(page)
    if not ingredients:
        return None

    total_mins = _parse_time(page.select_one(WPRM_TOTAL_TIME))
    if not total_mins:
        prep = _parse_time(page.select_one(WPRM_PREP_TIME))
        cook = _parse_time(page.select_one(WPRM_COOK_TIME))
        total_mins = (prep or 0) + (cook or 0) or None

    serv_tag = page.select_one(WPRM_SERVINGS)
    servings = _safe_int(serv_tag.get_text(strip=True)) if serv_tag else 4

    cat_tag   = page.select_one(WPRM_COURSE)
    dish_type = dish_label
    if cat_tag:
        raw = cat_tag.get_text(strip=True).split(":")[-1].strip()
        if raw:
            dish_type = raw

    nutrition = scrape_wprm_nutrition(page)

    return {
        "Recipe_ID":        int(hashlib.md5(url.encode()).hexdigest()[:8], 16),
        "Title":            title,
        "Dish_Type":        dish_type,
        "Prep_Time_Mins":   total_mins,
        "Servings":         servings,
        "Vegetarian":       False,
        "Ingredients":      ", ".join(ingredients),
        "Source_URL":       url,
        "Scraped_At":       datetime.utcnow().isoformat(),
        "Protein_g":        nutrition["Protein_g"],
        "Fat_g":            nutrition["Fat_g"],
        "Saturated_Fat_g":  nutrition["Saturated_Fat_g"],
        "Trans_Fat_g":      nutrition["Trans_Fat_g"],
        "Carbohydrates_g":  nutrition["Carbohydrates_g"],
        "Sugar_g":          nutrition["Sugar_g"],
        "Fiber_g":          nutrition["Fiber_g"],
        "Sodium_mg":        nutrition["Sodium_mg"],
        "Potassium_mg":     nutrition["Potassium_mg"],
        "Cholesterol_mg":   nutrition["Cholesterol_mg"],
        "Vitamin_A_IU":     nutrition["Vitamin_A_IU"],
        "Vitamin_C_mg":     nutrition["Vitamin_C_mg"],
        "Calcium_mg":       nutrition["Calcium_mg"],
        "Iron_mg":          nutrition["Iron_mg"],
    }

def _extract_wprm_ingredients(page: BeautifulSoup) -> list[str]:
    name_tags   = page.select(WPRM_INGREDIENT_NAME)
    amount_tags = page.select(WPRM_INGREDIENT_AMOUNT)
    unit_tags   = page.select(WPRM_INGREDIENT_UNIT)
    result = []
    for i, tag in enumerate(name_tags):
        name   = tag.get_text(strip=True)
        amount = amount_tags[i].get_text(strip=True) if i < len(amount_tags) else ""
        unit   = unit_tags[i].get_text(strip=True)   if i < len(unit_tags)   else ""
        full   = " ".join(filter(None, [amount, unit, name]))
        if full:
            result.append(full)
    return result

def _extract_fallback_ingredients(page: BeautifulSoup) -> list[str]:
    result  = []
    article = page.find("article") or page
    for li in article.find_all("li"):
        strong = li.find("strong")
        if strong:
            name = strong.get_text(strip=True)
            if name and len(name) < 50 and not name.endswith(":"):
                result.append(name)
    return result

def _parse_time(tag) -> int | None:
    return _safe_int(tag.get_text(strip=True)) if tag else None

# ==========================================
# PHASE 2: TRANSFORM
# ==========================================
def transform(records: list[dict]) -> pd.DataFrame:
    log.info("=" * 55)
    log.info("PHASE 2 - TRANSFORM: Cleaning & enriching data...")
    log.info("=" * 55)

    if not records:
        log.warning("No records to transform - returning empty DataFrame.")
        return pd.DataFrame()

    df            = pd.DataFrame(records)
    initial_count = len(df)
    log.info(f"  Raw records: {initial_count}")

    df = df.drop_duplicates(subset=["Recipe_ID"])
    log.info(f"  After dedup: {len(df)} (removed {initial_count - len(df)} duplicates)")

    for col in ALL_NUTRIENT_COLS:
        if col not in df.columns:
            df[col] = 0.0
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    # Missing Prep Time Fix
    median_time = df["Prep_Time_Mins"].median()
    if pd.isna(median_time):
        median_time = 45.0  # Safe default

    missing_time = df["Prep_Time_Mins"].isna().sum()
    df["Prep_Time_Mins"] = df["Prep_Time_Mins"].fillna(median_time).astype(int)
    if missing_time:
        log.info(f"  Filled {missing_time} missing prep times with median/default ({int(median_time)} mins)")

    before = len(df)
    df = df[df["Prep_Time_Mins"] > 0]
    log.info(f"  After quality filter: {len(df)} (removed {before - len(df)} junk rows)")

    df["Title"]     = df["Title"].str.strip().str.title()
    df["Dish_Type"] = df["Dish_Type"].str.strip().str.title()

    # Derived Dietary Tags (No Calorie focus)
    df["Is_Quick_Meal"]   = df["Prep_Time_Mins"] <= 30
    df["Is_High_Protein"] = df["Protein_g"] >= 25
    df["Is_Low_Carb"]     = df["Carbohydrates_g"] <= 20
    df["Is_Low_Fat"]      = df["Fat_g"] <= 15
    df["Is_Low_Sodium"]   = df["Sodium_mg"] <= 600
    df["Is_High_Fiber"]   = df["Fiber_g"] >= 5

    df["Protein_Tier"] = pd.cut(
        df["Protein_g"],
        bins=[0, 15, 30, float("inf")],
        labels=["Low", "Medium", "High"]
    )

    df["Ingredient_Count"] = df["Ingredients"].str.split(",").apply(len)

    log.info(f"\n  Final clean records: {len(df)}\n")
    return df

# ==========================================
# PHASE 3: LOAD
# ==========================================
def load(df: pd.DataFrame) -> None:
    log.info("=" * 55)
    log.info("PHASE 3 - LOAD: Writing to warehouse...")
    log.info("=" * 55)

    if df.empty:
        log.warning("DataFrame is empty - skipping load.")
        return

    df.to_csv(CSV_PATH, index=False)
    log.info(f"  CSV saved -> {CSV_PATH}")

    conn = sqlite3.connect(DB_PATH)
    try:
        df.to_sql("recipes", conn, if_exists="replace", index=False)

        conn.execute("CREATE INDEX IF NOT EXISTS idx_dish_type    ON recipes(Dish_Type)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_prep_time    ON recipes(Prep_Time_Mins)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_protein      ON recipes(Protein_g)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_carbs        ON recipes(Carbohydrates_g)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_fat          ON recipes(Fat_g)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_sodium       ON recipes(Sodium_mg)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_fiber        ON recipes(Fiber_g)")
        conn.commit()
        log.info(f"  SQLite warehouse updated -> {DB_PATH}")
    finally:
        conn.close()

    log.info(f"\n  SUCCESS - {len(df)} recipes loaded.\n")

# ==========================================
# PIPELINE ENTRY POINT
# ==========================================
def run_etl_pipeline():
    start = time.time()
    log.info("ETL PIPELINE STARTED\n")

    raw   = extract(DISH_CATEGORIES)   # Phase 1
    clean = transform(raw)             # Phase 2
    load(clean)                        # Phase 3

    elapsed = round(time.time() - start, 2)
    log.info(f"ETL PIPELINE COMPLETE in {elapsed}s")

if __name__ == "__main__":
    run_etl_pipeline()