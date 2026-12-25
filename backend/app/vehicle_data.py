#import the products from db.json


import json
from pathlib import Path
from contextlib import contextmanager
from database import get_db


def import_vehicles():

    # Step 1: Locate db.json
    json_path = Path(__file__).resolve().parents[2] / "db.json"

    # Step 2: Read JSON data
    with json_path.open(encoding="utf-8") as file:
        data = json.load(file)

    vehicles = data["vehicles"]

    # Step 3: Prepare SQL query
    query = """
        INSERT INTO vehicles (
            id, name, brand, category, vehicle_type,
            budget, image, description, fuel_type,
            transmission, seating_capacity, availability,
            price_per_day, currency, rating, stock,
            location, highlight, color, features
        )
        VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s
        )
        ON DUPLICATE KEY UPDATE
            name = VALUES(name),
            brand = VALUES(brand),
            category = VALUES(category),
            vehicle_type = VALUES(vehicle_type),
            budget = VALUES(budget),
            image = VALUES(image),
            description = VALUES(description),
            fuel_type = VALUES(fuel_type),
            transmission = VALUES(transmission),
            seating_capacity = VALUES(seating_capacity),
            availability = VALUES(availability),
            price_per_day = VALUES(price_per_day),
            currency = VALUES(currency),
            rating = VALUES(rating),
            stock = VALUES(stock),
            location = VALUES(location),
            highlight = VALUES(highlight),
            color = VALUES(color),
            features = VALUES(features)
    """

    # Step 4: Convert JSON records into SQL values
    values = []

    for vehicle in vehicles:

        values.append((
            str(vehicle["id"]),
            vehicle["name"],
            vehicle.get("brand"),
            vehicle.get("category"),
            vehicle.get("type"),
            vehicle.get("budget"),
            vehicle.get("image"),
            vehicle.get("description"),
            vehicle.get("fuelType"),
            vehicle.get("transmission"),
            vehicle.get("seatingCapacity"),
            vehicle.get("availability"),
            vehicle.get("pricePerDay"),
            vehicle.get("currency"),
            vehicle.get("rating"),
            vehicle.get("stock"),
            vehicle.get("location"),
            vehicle.get("highlight"),
            vehicle.get("color"),
            json.dumps(vehicle.get("features", []))
        ))

    # Step 5: Insert data into MySQL
    with contextmanager(get_db)() as db:
        try:
            with db.cursor() as cursor:
                cursor.executemany(query, values)

            db.commit()

            print(f"{len(values)} vehicles imported successfully!")

        except Exception:
            db.rollback()
            raise


if  __name__ == "__main__" :
    import_vehicles()

