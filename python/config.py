"""Central configuration, project paths, constants, and SQL Server connection helpers."""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote_plus

import pyodbc
from dotenv import load_dotenv
from sqlalchemy import Engine, create_engine

# Project directory layout
BASE_DIR: Path = Path(__file__).resolve().parent.parent
DATA_RAW_DIR: Path = BASE_DIR / "data" / "raw"
DATA_PROCESSED_DIR: Path = BASE_DIR / "data" / "processed"
DATA_EXPORTS_DIR: Path = BASE_DIR / "data" / "exports"
REPORTS_EDA_DIR: Path = BASE_DIR / "reports" / "eda"
REPORTS_INSIGHTS_DIR: Path = BASE_DIR / "reports" / "business_insights"
SQL_DIR: Path = BASE_DIR / "sql"

# Ensure writable Matplotlib config/cache directory (avoids permission errors in restricted profiles)
os.environ.setdefault(
    "MPLCONFIGDIR",
    str(Path(tempfile.gettempdir()) / "quick_commerce_mpl_cache"),
)

# Load environment variables from .env if present (never hardcode secrets)
load_dotenv(BASE_DIR / ".env")

# Reproducibility & dataset scale constants
RANDOM_SEED: int = 42
SIMULATION_YEAR: int = 2025
N_CUSTOMERS: int = 3_000
N_PRODUCTS: int = 100
N_DISCOUNTS: int = 5
N_ORDERS: int = 10_000

# Canonical business definitions
REVENUE_POLICY: str = (
    "Net merchandise sales after allocated discounts on Delivered orders only, "
    "excluding taxes and delivery charges."
)

CITIES: tuple[str, ...] = (
    "Bengaluru",
    "Mumbai",
    "Delhi",
    "Hyderabad",
    "Pune",
    "Bhopal",
)

CUSTOMER_SEGMENTS: tuple[str, ...] = ("New", "Regular", "Premium")

CATEGORIES: tuple[str, ...] = (
    "Fruits and Vegetables",
    "Dairy and Bakery",
    "Snacks",
    "Beverages",
    "Personal Care",
    "Household Essentials",
    "Packaged Food",
    "Meat and Seafood",
)

PAYMENT_METHODS: tuple[str, ...] = (
    "UPI",
    "Cash on Delivery",
    "Credit Card",
    "Debit Card",
    "Wallet",
)

ORDER_STATUSES: tuple[str, ...] = ("Delivered", "Cancelled", "Returned")

RAW_FILENAMES: dict[str, str] = {
    "customers": "customers.csv",
    "products": "products.csv",
    "discounts": "discounts.csv",
    "orders": "orders.csv",
    "order_items": "order_items.csv",
    "payments": "payments.csv",
    "deliveries": "deliveries.csv",
}


@dataclass(frozen=True)
class SQLConfig:
    """SQL Server connection parameters loaded from environment variables."""

    server: str
    database: str
    driver: str
    trust_certificate: str
    auth_mode: str
    username: str
    password: str


def get_sql_config() -> SQLConfig:
    """Read SQL Server settings from environment variables with safe defaults."""
    return SQLConfig(
        server=os.getenv("SQL_SERVER", "localhost").strip(),
        database=os.getenv("SQL_DATABASE", "QuickCommerceDB").strip(),
        driver=os.getenv("SQL_DRIVER", "ODBC Driver 18 for SQL Server").strip(),
        trust_certificate=os.getenv("SQL_TRUST_CERTIFICATE", "yes").strip(),
        auth_mode=os.getenv("SQL_AUTH_MODE", "windows").strip().lower(),
        username=os.getenv("SQL_USERNAME", "").strip(),
        password=os.getenv("SQL_PASSWORD", "").strip(),
    )


def get_odbc_connection_string(database: str | None = None) -> str:
    """Build an ODBC connection string supporting Windows or SQL auth and named instances."""
    cfg = get_sql_config()
    target_db = database or cfg.database
    parts = [
        f"DRIVER={{{cfg.driver}}}",
        f"SERVER={cfg.server}",
        f"DATABASE={target_db}",
        f"TrustServerCertificate={cfg.trust_certificate}",
        "Encrypt=yes",
    ]
    if cfg.auth_mode == "sql":
        if not cfg.username:
            raise ValueError("SQL_USERNAME must be set when SQL_AUTH_MODE=sql.")
        parts.append(f"UID={cfg.username}")
        parts.append(f"PWD={cfg.password}")
    else:
        parts.append("Trusted_Connection=yes")
    return ";".join(parts) + ";"


def get_pyodbc_connection(
    database: str | None = None,
    autocommit: bool = False,
    timeout: int = 15,
) -> pyodbc.Connection:
    """Open and return a pyodbc connection to SQL Server."""
    conn_str = get_odbc_connection_string(database=database)
    return pyodbc.connect(conn_str, autocommit=autocommit, timeout=timeout)


def get_sqlalchemy_engine(database: str | None = None) -> Engine:
    """Create a SQLAlchemy Engine backed by pyodbc with fast_executemany enabled."""
    odbc_str = get_odbc_connection_string(database=database)
    url = f"mssql+pyodbc:///?odbc_connect={quote_plus(odbc_str)}"
    return create_engine(url, fast_executemany=True, future=True)
