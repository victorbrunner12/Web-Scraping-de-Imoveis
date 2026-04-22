import asyncio
import sqlite3
from pathlib import Path
from datetime import datetime

DATABASE_DIR = Path("database")
DATABASE_PATH = DATABASE_DIR / "houses_filtered.db"

def create_database():
    """
    Create database, table and BI views if not exists
    """
    # Ensure database directory exists
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    db_already_exists = DATABASE_PATH.exists()

    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()

        if db_already_exists:
            print("Database already exists. Using existing database.")
        else:
            print(f"Creating new database in {DATABASE_PATH}")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS properties (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                website TEXT NOT NULL,
                url_house TEXT UNIQUE NOT NULL,
                description TEXT,
                location_house TEXT,
                street_address TEXT,
                area_m2 INTEGER,
                bedrooms INTEGER,
                bathrooms INTEGER,
                parking_spaces INTEGER,
                house_price INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        print("Table 'properties' ready.")

        create_views(cursor)

        conn.commit()
        conn.close()

        print("Database setup completed successfully.")

    except Exception as ex:
        print(f"Database creation error: {ex}")

def save_properties(data: list, website: str = None):
    """
    Save scraped properties into SQLite database
    """
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()

        insert_query = """
            INSERT OR IGNORE INTO properties (
                website,
                url_house,
                description,
                location_house,
                street_address,
                area_m2,
                bedrooms,
                bathrooms,
                parking_spaces,
                house_price
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

        inserted = 0

        for item in data:
            cursor.execute(
                insert_query,
                (
                    item.get("website"),
                    item.get("url_house"),
                    item.get("description"),
                    item.get("location_house"),
                    item.get("street_address"),
                    item.get("area_m2"),
                    item.get("bedrooms"),
                    item.get("bathrooms"),
                    item.get("parking_spaces"),
                    item.get("house_price"),
                )
            )

            if cursor.rowcount == 1:
                inserted += 1

        conn.commit()
        conn.close()

        print(f"{inserted} new properties inserted ({website}).")

    except Exception as ex:
        print(f"Error inserting data into database: {ex}")

async def sqlite_writer(queue: asyncio.Queue):
    try:
        buff = []
        BATCH_SIZE = 50

        while True:
            item = await queue.get()

            if item is None:
                break # encerra se for none

            buff.append(item)

            if len(buff) >= BATCH_SIZE:
                save_properties(buff)
                buff.clear()

            queue.task_done()

        if buff:
            save_properties(buff)
    except Exception as ex:
        print(f"Error to write data in sqlite_writter: {ex}")

def create_views(cursor):
    """
    Create analytical views for Power BI
    """
    # Average price by website
    cursor.execute("""
        CREATE VIEW IF NOT EXISTS vw_avg_price_by_website AS
        SELECT
            website,
            COUNT(*) AS total_properties,
            AVG(house_price) AS avg_price,
            MIN(house_price) AS min_price,
            MAX(house_price) AS max_price
        FROM properties
        WHERE house_price IS NOT NULL
        GROUP BY website;
    """)

    # Average price by location
    cursor.execute("""
        CREATE VIEW IF NOT EXISTS vw_avg_price_by_location AS
        SELECT
            location_house,
            COUNT(*) AS total_properties,
            AVG(house_price) AS avg_price
        FROM properties
        WHERE location_house IS NOT NULL
        GROUP BY location_house;
    """)

    # Average price by website and location
    cursor.execute("""
        CREATE VIEW IF NOT EXISTS vw_avg_price_by_website_location AS
        SELECT
            website,
            location_house,
            COUNT(*) AS total_properties,
            AVG(house_price) AS avg_price
        FROM properties
        WHERE location_house IS NOT NULL
        GROUP BY website, location_house;
    """)

    # Price per m²
    cursor.execute("""
        CREATE VIEW IF NOT EXISTS vw_price_per_m2 AS
        SELECT
            website,
            location_house,
            house_price,
            area_m2,
            (house_price * 1.0 / area_m2) AS price_per_m2
        FROM properties
        WHERE house_price IS NOT NULL AND area_m2 > 0;
    """)

    # Property distribution
    cursor.execute("""
        CREATE VIEW IF NOT EXISTS vw_property_distribution AS
        SELECT
            bedrooms,
            bathrooms,
            parking_spaces,
            COUNT(*) AS total_properties
        FROM properties
        GROUP BY bedrooms, bathrooms, parking_spaces;
    """)

    print("Power BI views created/verified.")
