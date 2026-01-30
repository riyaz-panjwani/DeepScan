from pathlib import Path

# 1. Project Root & Directory Management
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
ANCHOR_DIR = DATA_DIR / "anchors"
RESULTS_DIR = DATA_DIR / "captured"

# Automatically ensure directories exist for your scan
for folder in [ANCHOR_DIR, RESULTS_DIR]:
    folder.mkdir(parents=True, exist_ok=True)

# 2. Target Information
# Update this with his actual full name for the Google Dorking phase
TARGET_NAME = "Rakshit" 
# His Instagram handle for the Social Graph Pivot
TARGET_INSTA = "icrazyrakshit"

# 3. Model Hyperparameters
# 0.50 is the 'sweet spot' for Facenet + Cosine on non-famous targets
CONFIDENCE_THRESHOLD = 0.50 

# 4. Scraper Settings
# Set to False so you can manually log in to Instagram the first time
HEADLESS_MODE = False  
SCROLL_COUNT = 3