from pathlib import Path

# ==========================
# PROJECT PATHS
# ==========================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATASET_DIR = PROJECT_ROOT / "datasets"
LOG_DIR = PROJECT_ROOT / "logs"
MODELS_DIR = PROJECT_ROOT / "models"

DATASET_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

# ==========================
# DEFAULT MARKET
# ==========================

DEFAULT_SYMBOL = "XAUUSD"
DEFAULT_TIMEFRAME = "M15"
DEFAULT_BARS = 100000

# ==========================
# TRADING
# ==========================

LOT_SIZE = 0.01
MAGIC_NUMBER = 20260717
MAX_OPEN_TRADES = 1
DEVIATION = 20

# ==========================
# AI / ML
# ==========================

MIN_CONFIDENCE = 0.70
ENSEMBLE_WEIGHTS = [0.5, 0.3, 0.2]  # XGBoost, LightGBM, RandomForest

DATASET_PATH = str(DATASET_DIR / "XAUUSD_ML_100k.parquet")
MODEL_PATH_XGB = str(MODELS_DIR / "xgboost_gold.pkl")
MODEL_PATH_LGB = str(MODELS_DIR / "lightgbm_gold.pkl")
MODEL_PATH_RF = str(MODELS_DIR / "rf_gold.pkl")

# ==========================
# RISK MANAGEMENT
# ==========================

RISK_PERCENT = 0.01          # 1% risque par trade
RISK_REWARD_RATIO = 2.0      # Ratio R:R
ATR_MULTIPLIER = 2           # Multiplicateur ATR pour SL
MAX_DAILY_LOSS = 0.03        # 3% perte max journaliere
MAX_CONSECUTIVE_LOSSES = 3   # Pertes consecutives max avant pause
MAX_DRAWDOWN = 0.10          # 10% drawdown max
DAILY_TARGET_PROFIT = 0.02   # Objectif de profit journalier 2%

# ==========================
# FILTERS
# ==========================

MAX_SPREAD = 40
ALLOW_WEEKEND = False
NEWS_FILTER = True
MIN_CONFIDENCE_THRESHOLD = 0.40  # Seuil minimum pour backtest
CONFIDENCE_THRESHOLD_LIVE = 0.70  # Seuil minimum pour trading live
# Confiance au-dessus de laquelle le trade s'execute en priorite (le score global
# est ignore, mais les protections de risque dures restent actives :
# news high, spread trop eleve, position deja ouverte, DXY contradictoire)
HIGH_CONFIDENCE_OVERRIDE = 0.90

# ==========================
# DXY CONFIRMATION (macro filter)
# ==========================
# Le broker ne propose pas de symbole DXY reel.
# On construit un proxy DXY synthetique a partir des paires majeures
# (moyenne geometrique ponderee, comme le vrai U.S. Dollar Index).
#
# Paires majeures et poids officiels du DXY (approx. sur les 4 paires) :
#   EURUSD  57.6%  (USD en devise de cotation -> exposant NEGATIF)
#   USDJPY  13.6%  (USD en devise de base   -> exposant POSITIF)
#   GBPUSD  11.9%  (USD en devise de cotation -> exposant NEGATIF)
#   USDCHF   3.6%  (USD en devise de base   -> exposant POSITIF)
#
# Formule : DXY = 50.14348112 * EURUSD^(-0.576) * USDJPY^(0.136)
#                  * GBPUSD^(-0.119) * USDCHF^(0.036)
DXY_SYMBOL = "DXY_SYNTHETIC"          # symbole virtuel (pas de quote MT5)
DXY_TIMEFRAME = "M15"
DXY_LOOKBACK = 20
# Variation DXY minimale (%) pour declarer une tendance BULL ou BEAR
DXY_THRESHOLD_PCT = 0.05
# Si True, un trade est refuse quand le DXY contredit le signal
DXY_REQUIRE_CONFIRMATION = True

# Paires majeures composant le proxy DXY (ordre de resolution chez le broker)
DXY_PAIRS = ["EURUSD", "USDJPY", "GBPUSD", "USDCHF"]
# Ponderation de chaque paire (exposants de la formule DXY)
DXY_PAIR_WEIGHTS = {
    "EURUSD": -0.576,
    "USDJPY": 0.136,
    "GBPUSD": -0.119,
    "USDCHF": 0.036,
}
# Constante de normalisation du DXY (138.8933570 est la valeur officielle
# pour les 6 paires ; on reduit pour les 4 paires -> ~50.14)
DXY_BASE = 50.14348112

# ==========================
# SESSIONS (UTC hours)
# ==========================
# Heures UTC d'ouverture/fermeture des sessions majeures
SESSION_TOKYO = (0, 9)        # 00h - 09h UTC
SESSION_LONDON = (7, 16)      # 07h - 16h UTC
SESSION_NEWYORK = (12, 21)    # 12h - 21h UTC
SESSION_SYDNEY = (21, 6)      # 21h - 06h UTC (chevauche minuit)

# ==========================
# NEWS (economic calendar)
# ==========================
# Activation du filtre news
NEWS_ENABLED = True
# Clefs API en rotation automatique (Finnhub -> FMP -> Marketaux)
NEWS_API_KEYS = {
    "finnhub": "d9n1h81r01qlajg2ujlgd9n1h81r01qlajg2ujm0",
    "fmp": "89uVbi9yx7HnVYpsuvRXrA8wduHndyjL",
    "marketaux": "nFmLYXttfodZpN22A3s5qErgzG6WTHUPCn3GpaI4",
}
# Ordre de rotation des APIs
NEWS_API_ORDER = ["finnhub", "fmp", "marketaux"]
# Temps (secondes) avant de re-essayer une API en erreur
NEWS_ROTATION_TIMEOUT = 3600
# Impact qui bloque totalement le trade
NEWS_BLOCK_IMPACT = ["high"]
# Impact qui penalise le score (score = 0.2)
NEWS_PENALIZE_IMPACT = ["medium"]
# Fenetre (heures) avant l'evenement pour prendre en compte la news
NEWS_LOOKAHEAD_HOURS = 2
# Cache (secondes) entre deux appels API news
NEWS_CACHE_SECONDS = 300

# ==========================
# LIQUIDITY (market depth)
# ==========================
LIQUIDITY_ENABLED = True
# Nombre de niveaux de prix a analyser dans le market book
LIQUIDITY_DEPTH_LEVELS = 3

# ==========================
# VOLUME (confirmation par le volume)
# ==========================
VOLUME_ENABLED = True

# ==========================
# STRATEGY SCORE
# ==========================
# Poids de chaque facteur dans le score (somme = 1.0)
SCORE_WEIGHTS = {
    "ia": 0.40,         # Confiance du modele IA (facteur dominant)
    "trend": 0.13,      # Tendance Gold (EMA)
    "dxy": 0.10,        # Confirmation macro DXY
    "news": 0.10,       # Filtre news economiques
    "session": 0.07,    # Session de trading ideale
    "spread": 0.06,     # Spread favorable
    "risk": 0.06,       # Gestion du risque
    "volume": 0.05,     # Confirmation par le volume
    "liquidity": 0.03,  # Profondeur de marche
}
# Score minimum pour autoriser un trade (0-100)
SCORE_TRADE_THRESHOLD = 70

# Bonus sessions (multiplicateur de composante session)
SESSION_QUALITY = {
    "london": 1.0,          # London = tres liquide pour l'or
    "newyork": 1.0,         # New York = tres liquide
    "london_newyork": 1.0,  # Overlap London/NY = le meilleur
    "tokyo": 0.5,           # Tokyo = moins de volume or
    "sydney": 0.4,          # Sydney = faible volume
    "off": 0.2,             # Hors sessions = tres faible
    "weekend": 0.0,         # Weekend = interdit
}

# ==========================
# BACKTEST
# ==========================

BACKTEST_CAPITAL = 5000
BACKTEST_RISK = 0.01
BACKTEST_ATR_MULTIPLIER = 1.5
BACKTEST_REWARD_RATIO = 2
BACKTEST_LOOKAHEAD = 20
BACKTEST_MAX_BUY = 3
BACKTEST_MAX_SELL = 3
