import random
from datetime import date, timedelta

from sqlalchemy import delete, func, select

from app import models
from app.database import SessionLocal
from seed import seed as seed_base

DAYS = 90

# Each restaurant gets a "personality" so the dashboard has something to compare.
# All of this is invented demo data. It is not meant to describe the real restaurants.
PROFILES = {
    "Ratina": {  # big and busy, lots of meat
        "waste_volume": 1.4, "weekend_waste": 1.2, "trend": 0.0,
        "categories": {"Meat": 1.5},
        "reasons": {"expired": 5, "old": 3, "other": 1},
    },
    "Duo": {  # well run: low waste
        "waste_volume": 0.55, "weekend_waste": 1.1, "trend": 0.0,
        "categories": {},
        "reasons": {"old": 4, "expired": 2, "other": 0.5},
    },
    "Palokka": {  # big weekend overproduction
        "waste_volume": 0.9, "weekend_waste": 2.2, "trend": 0.0,
        "categories": {"Bakery": 2.0, "Dairy": 1.5},
        "reasons": {"old": 5, "expired": 2, "other": 1},
    },
    "Seppä": {  # seafood-heavy
        "waste_volume": 1.0, "weekend_waste": 1.2, "trend": 0.0,
        "categories": {"Fish": 3.0},
        "reasons": {"expired": 6, "old": 2, "other": 0.5},
    },
    "Sokkari": {  # improving over time
        "waste_volume": 1.0, "weekend_waste": 1.2, "trend": -0.9,
        "categories": {"Vegetables": 2.0},
        "reasons": {"old": 4, "expired": 3, "other": 1},
    },
    "Pori": {  # smaller, steady, dry goods
        "waste_volume": 0.7, "weekend_waste": 1.3, "trend": 0.0,
        "categories": {"Dry goods": 1.6},
        "reasons": {"expired": 3, "old": 3, "other": 1},
    },
}


def generate():
    rng = random.Random(42)  # fixed seed: same data every run
    seed_base()  # make sure restaurants and ingredients exist
    today = date.today()

    with SessionLocal() as db:
        # Demo data only: this wipes ALL existing waste entries
        db.execute(delete(models.WasteEntry))

        ingredients = db.scalars(select(models.Ingredient)).all()
        restaurants = {r.name: r for r in db.scalars(select(models.Restaurant))}

        for name, profile in PROFILES.items():
            restaurant = restaurants.get(name)
            if restaurant is None:
                continue

            ingredient_weights = [profile["categories"].get(i.category, 1.0) for i in ingredients]
            reason_names = list(profile["reasons"])
            reason_weights = list(profile["reasons"].values())

            for offset in range(DAYS):
                day = today - timedelta(days=DAYS - 1 - offset)
                weekend = day.weekday() >= 5
                progress = offset / (DAYS - 1)
                trend_factor = 1 + profile["trend"] * (progress - 0.5)

                expected = 6 * profile["waste_volume"] * (profile["weekend_waste"] if weekend else 1) * trend_factor
                for _ in range(max(0, round(rng.gauss(expected, 1.5)))):
                    ingredient = rng.choices(ingredients, weights=ingredient_weights)[0]
                    quantity = round(min(max(rng.lognormvariate(0.1, 0.7), 0.1), 12), 3)
                    db.add(
                        models.WasteEntry(
                            restaurant_id=restaurant.id,
                            ingredient_id=ingredient.id,
                            quantity_kg=quantity,
                            # Prices drift a little over time in real life
                            price_per_kg=round(ingredient.price_per_kg * rng.uniform(0.94, 1.06), 2),
                            reason=rng.choices(reason_names, weights=reason_weights)[0],
                            waste_date=day,
                        )
                    )
        db.commit()

        entries = db.scalar(select(func.count(models.WasteEntry.id)))
        print(f"Created {entries} demo waste entries over {DAYS} days for {len(PROFILES)} restaurants.")


if __name__ == "__main__":
    generate()