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
        logging.FileHandler("api_ingestion.log", encoding="utf-8"),
        logging.StreamHandler(
            stream=open(sys.stdout.fileno(), mode="w", encoding="utf-8", closefd=False)
        ),
    ],
)
log = logging.getLogger(__name__)

# ==========================================
# CONFIG
# ==========================================
BASE_URL      = "https://panlasangpinoy.com/categories/recipes/"
DB_PATH       = "filipino_food_warehouse.db"
CSV_PATH      = "filipino_recipes_scraped.csv"
MAX_RECIPES   = 15
REQUEST_DELAY = 1.5

SCRAPE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# ==========================================
# WPRM SELECTORS — ingredients & timing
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
# WPRM NUTRITION SELECTORS
# Panlasang Pinoy embeds per-recipe nutrition
# data via the WP Recipe Maker plugin block.
#
# HTML structure (simplified):
#   .wprm-nutrition-label-container
#     .wprm-nutrition-label-calories-calories  ← kcal value
#     [class*="-container-protein"]
#       .wprm-nutrition-label-text-nutrition-value  ← e.g. "32"
#     [class*="-container-fat"] ...
#     [class*="-container-carbohydrates"] ...
#     ... (all nutrients below)
# ==========================================
WPRM_NUTRITION_CONTAINER  = ".wprm-nutrition-label-container"
WPRM_NUTRITION_CALORIES   = ".wprm-nutrition-label-calories-calories"
WPRM_NUTRIENT_VALUE_CLASS = "wprm-nutrition-label-text-nutrition-value"

# Mapping: output column -> WPRM class suffix
WPRM_NUTRIENT_MAP = {
    # Macros
    "Protein_g":        "protein",
    "Fat_g":            "fat",
    "Saturated_Fat_g":  "saturatedfat",
    "Trans_Fat_g":      "transfat",
    "Carbohydrates_g":  "carbohydrates",
    "Sugar_g":          "sugar",
    "Fiber_g":          "fiber",
    # Micros
    "Sodium_mg":        "sodium",
    "Potassium_mg":     "potassium",
    "Cholesterol_mg":   "cholesterol",
    "Vitamin_A_IU":     "vitamin_a",
    "Vitamin_C_mg":     "vitamin_c",
    "Calcium_mg":       "calcium",
    "Iron_mg":          "iron",
}

ALL_NUTRIENT_COLS = ["Total_Kcal"] + list(WPRM_NUTRIENT_MAP.keys())

# Fallback seed data — used when live scraping fails
# Nutrition values are approximate placeholders; the live scraper
# will replace these with real WPRM data when available.
FALLBACK_DATA = [
    {
        "Title": "Chicken Adobo",  "Dish_Type": "Main Course",
        "Prep_Time_Mins": 40, "Total_Kcal": 520.0, "Protein_g": 38.0,
        "Fat_g": 28.0, "Saturated_Fat_g": 8.0, "Trans_Fat_g": 0.0,
        "Carbohydrates_g": 6.0, "Sugar_g": 2.0, "Fiber_g": 0.5,
        "Sodium_mg": 820.0, "Potassium_mg": 310.0, "Cholesterol_mg": 110.0,
        "Vitamin_A_IU": 120.0, "Vitamin_C_mg": 4.0, "Calcium_mg": 22.0,
        "Iron_mg": 2.5,
        "Ingredients": "chicken, soy sauce, vinegar, garlic, bay leaf, peppercorns",
    },
    {
        "Title": "Pork Sinigang",  "Dish_Type": "Soup",
        "Prep_Time_Mins": 60, "Total_Kcal": 380.0, "Protein_g": 28.0,
        "Fat_g": 18.0, "Saturated_Fat_g": 6.0, "Trans_Fat_g": 0.0,
        "Carbohydrates_g": 12.0, "Sugar_g": 4.0, "Fiber_g": 3.0,
        "Sodium_mg": 740.0, "Potassium_mg": 520.0, "Cholesterol_mg": 80.0,
        "Vitamin_A_IU": 1400.0, "Vitamin_C_mg": 28.0, "Calcium_mg": 60.0,
        "Iron_mg": 3.2,
        "Ingredients": "pork ribs, tamarind, tomatoes, kangkong, radish, onion",
    },
    {
        "Title": "Pancit Canton",  "Dish_Type": "Main Course",
        "Prep_Time_Mins": 30, "Total_Kcal": 420.0, "Protein_g": 22.0,
        "Fat_g": 10.0, "Saturated_Fat_g": 2.5, "Trans_Fat_g": 0.0,
        "Carbohydrates_g": 58.0, "Sugar_g": 5.0, "Fiber_g": 2.0,
        "Sodium_mg": 680.0, "Potassium_mg": 280.0, "Cholesterol_mg": 65.0,
        "Vitamin_A_IU": 900.0, "Vitamin_C_mg": 12.0, "Calcium_mg": 45.0,
        "Iron_mg": 2.0,
        "Ingredients": "canton noodles, chicken, shrimp, cabbage, carrots, soy sauce",
    },
    {
        "Title": "Kare-Kare",      "Dish_Type": "Main Course",
        "Prep_Time_Mins": 90, "Total_Kcal": 650.0, "Protein_g": 42.0,
        "Fat_g": 38.0, "Saturated_Fat_g": 14.0, "Trans_Fat_g": 0.0,
        "Carbohydrates_g": 22.0, "Sugar_g": 6.0, "Fiber_g": 4.0,
        "Sodium_mg": 960.0, "Potassium_mg": 480.0, "Cholesterol_mg": 130.0,
        "Vitamin_A_IU": 500.0, "Vitamin_C_mg": 8.0, "Calcium_mg": 55.0,
        "Iron_mg": 4.0,
        "Ingredients": "oxtail, banana blossom, eggplant, peanut butter, bagoong",
    },
    {
        "Title": "Tinolang Manok", "Dish_Type": "Soup",
        "Prep_Time_Mins": 50, "Total_Kcal": 310.0, "Protein_g": 30.0,
        "Fat_g": 12.0, "Saturated_Fat_g": 3.0, "Trans_Fat_g": 0.0,
        "Carbohydrates_g": 10.0, "Sugar_g": 2.0, "Fiber_g": 2.5,
        "Sodium_mg": 620.0, "Potassium_mg": 390.0, "Cholesterol_mg": 75.0,
        "Vitamin_A_IU": 2200.0, "Vitamin_C_mg": 35.0, "Calcium_mg": 70.0,
        "Iron_mg": 2.8,
        "Ingredients": "chicken, green papaya, malunggay, ginger, garlic, fish sauce",
    },
]


# ==========================================
# WPRM NUTRITION SCRAPER
# ==========================================
def scrape_wprm_nutrition(page: BeautifulSoup) -> dict:
    """
    Parse the WPRM nutrition label block from a Panlasang Pinoy recipe page.
    Returns per-serving macros and micros as a dict.
    Any missing nutrient defaults to 0.0.
    """
    result = {col: 0.0 for col in ALL_NUTRIENT_COLS}

    container = page.select_one(WPRM_NUTRITION_CONTAINER)
    if not container:
        log.debug("    No WPRM nutrition block found.")
        return result

    # Calories
    cal_tag = container.select_one(WPRM_NUTRITION_CALORIES)
    if cal_tag:
        result["Total_Kcal"] = _safe_float(cal_tag.get_text(strip=True))

    # Macros + micros
    for field, wprm_suffix in WPRM_NUTRIENT_MAP.items():
        selector = f"[class*='wprm-nutrition-label-text-nutrition-container-{wprm_suffix}']"
        block = container.select_one(selector)
        if not block:
            continue
        val_tag = block.select_one(f".{WPRM_NUTRIENT_VALUE_CLASS}")
        if val_tag:
            result[field] = _safe_float(val_tag.get_text(strip=True))

    log.info(
        f"    WPRM nutrition: {result['Total_Kcal']} kcal | "
        f"P:{result['Protein_g']}g  F:{result['Fat_g']}g  "
        f"C:{result['Carbohydrates_g']}g  Na:{result['Sodium_mg']}mg"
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
# STEP 1: COLLECT LINKS
# ==========================================
def get_recipe_links(max_links: int = MAX_RECIPES) -> list[str]:
    links    = []
    seen     = set()
    page_num = 1

    log.info("Fetching recipe index pages...")

    while len(links) < max_links:
        url = BASE_URL if page_num == 1 else f"{BASE_URL}page/{page_num}/"

        try:
            response = requests.get(url, headers=SCRAPE_HEADERS, timeout=10)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            log.error(f"Failed to load listing page {page_num}: {e}")
            break

        soup          = BeautifulSoup(response.text, "html.parser")
        new_this_page = 0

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
                new_this_page += 1

        log.info(f"  Page {page_num}: +{new_this_page} links (total {len(links)})")

        if new_this_page == 0:
            break

        page_num += 1
        time.sleep(REQUEST_DELAY)

    log.info(f"Collected {len(links)} unique recipe links.\n")
    return links[:max_links]


# ==========================================
# STEP 2: SCRAPE ONE RECIPE PAGE
# ==========================================
def scrape_recipe_page(url: str) -> dict | None:
    try:
        res = requests.get(url, headers=SCRAPE_HEADERS, timeout=10)
        res.raise_for_status()
    except requests.exceptions.RequestException as e:
        log.warning(f"  Could not fetch {url}: {e}")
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
        total_mins = (prep or 0) + (cook or 0) or 45

    serv_tag  = page.select_one(WPRM_SERVINGS)
    servings  = _safe_int(serv_tag.get_text(strip=True)) if serv_tag else 4

    cat_tag   = page.select_one(WPRM_COURSE)
    dish_type = "Scraped"
    if cat_tag:
        raw = cat_tag.get_text(strip=True).split(":")[-1].strip()
        if raw:
            dish_type = raw

    # *** Scrape WPRM nutrition block ***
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
        "Total_Kcal":       nutrition["Total_Kcal"],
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
# STEP 3: FULL SCRAPE
# ==========================================
def scrape_panlasang_pinoy() -> list[dict]:
    log.info("=" * 55)
    log.info("SCRAPER - panlasangpinoy.com/categories/recipes/")
    log.info("=" * 55)

    links = get_recipe_links()
    if not links:
        return []

    recipes = []
    for i, link in enumerate(links, 1):
        log.info(f"[{i}/{len(links)}] {link}")
        result = scrape_recipe_page(link)
        if result:
            recipes.append(result)
            n = len(result["Ingredients"].split(","))
            log.info(
                f"  OK - '{result['Title']}' | {result['Dish_Type']} | "
                f"{result['Prep_Time_Mins']}mins | {n} ingredients | "
                f"{result['Total_Kcal']} kcal | "
                f"P:{result['Protein_g']}g  C:{result['Carbohydrates_g']}g  "
                f"F:{result['Fat_g']}g"
            )
        else:
            log.warning("  SKIP")
        time.sleep(REQUEST_DELAY)

    log.info(f"\nDone - {len(recipes)}/{len(links)} pages parsed.\n")
    return recipes


# ==========================================
# STEP 4: LOAD
# ==========================================
def load_to_warehouse(df: pd.DataFrame, table: str = "scraped_recipes") -> None:
    conn = sqlite3.connect(DB_PATH)
    try:
        df.to_sql(table, conn, if_exists="replace", index=False)
        conn.execute(f"CREATE INDEX IF NOT EXISTS idx_scrape_dish    ON {table}(Dish_Type)")
        conn.execute(f"CREATE INDEX IF NOT EXISTS idx_scrape_time    ON {table}(Prep_Time_Mins)")
        conn.execute(f"CREATE INDEX IF NOT EXISTS idx_scrape_kcal    ON {table}(Total_Kcal)")
        conn.execute(f"CREATE INDEX IF NOT EXISTS idx_scrape_protein ON {table}(Protein_g)")
        conn.execute(f"CREATE INDEX IF NOT EXISTS idx_scrape_carbs   ON {table}(Carbohydrates_g)")
        conn.execute(f"CREATE INDEX IF NOT EXISTS idx_scrape_sodium  ON {table}(Sodium_mg)")
        conn.commit()
        log.info(f"SQLite: {len(df)} rows -> table '{table}' in {DB_PATH}")
    finally:
        conn.close()


# ==========================================
# MAIN
# ==========================================
def load_data():
    scraped = scrape_panlasang_pinoy()

    if not scraped:
        log.warning("No scraped data - using fallback seed dataset.")
        for i, row in enumerate(FALLBACK_DATA, 1):
            row.update({
                "Recipe_ID":  i,
                "Servings":   4,
                "Vegetarian": False,
                "Source_URL": "",
                "Scraped_At": datetime.utcnow().isoformat(),
            })
        scraped = FALLBACK_DATA

    df = pd.DataFrame(scraped)

    # Ensure all nutrient columns exist with correct dtype
    for col in ALL_NUTRIENT_COLS:
        if col not in df.columns:
            df[col] = 0.0
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    df = df.drop_duplicates(subset=["Recipe_ID"])
    df["Title"]         = df["Title"].str.strip().str.title()
    df["Dish_Type"]     = df["Dish_Type"].str.strip().str.title()
    df["Is_Quick_Meal"] = df["Prep_Time_Mins"] <= 30
    df["Is_High_Protein"] = df["Protein_g"] >= 25
    df["Is_Low_Carb"]     = df["Carbohydrates_g"] <= 20
    df["Is_Low_Sodium"]   = df["Sodium_mg"] <= 600

    df.to_csv(CSV_PATH, index=False, encoding="utf-8")
    log.info(f"CSV saved -> {CSV_PATH}")
    load_to_warehouse(df)
    log.info(f"SUCCESS - {len(df)} recipes ready.")


if __name__ == "__main__":
    load_data()