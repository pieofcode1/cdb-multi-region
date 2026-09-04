"""
Seed Data – populates the container with sample order data.
Useful if you want pre-existing data before running demos.
"""

import random

from demos.cosmosdb import config
from demos.cosmosdb.client_factory import get_client, get_container
from helpers import banner, sub_banner, success, info, new_id, utcnow_iso, print_table


PRODUCTS = [
    ("Laptop Pro 15", 1299.99),
    ("Tablet Air", 599.99),
    ("Smartphone X", 999.99),
    ("4K Monitor", 449.99),
    ("Mechanical Keyboard", 149.99),
    ("Wireless Mouse", 79.99),
    ("Noise-Cancel Headset", 299.99),
    ("USB-C Hub", 49.99),
    ("Webcam HD", 89.99),
    ("External SSD 1TB", 129.99),
]

STATUSES = ["created", "processing", "shipped", "delivered", "cancelled"]
CUSTOMERS = [f"customer-{i:03d}" for i in range(1, 21)]


def generate_orders(count: int = 50) -> list[dict]:
    """Generate realistic dummy orders."""
    orders = []
    for i in range(count):
        product, base_price = random.choice(PRODUCTS)
        qty = random.randint(1, 10)
        region = random.choice(config.REGIONS)
        orders.append({
            "id": new_id(),
            "regionId": region.replace(" ", ""),
            "orderId": f"ORD-{i + 1:05d}",
            "product": product,
            "quantity": qty,
            "unitPrice": base_price,
            "totalPrice": round(base_price * qty, 2),
            "status": random.choice(STATUSES),
            "customerId": random.choice(CUSTOMERS),
            "sourceRegion": region,
            "createdAt": utcnow_iso(),
        })
    return orders


def main():
    banner("Seed Data – Populating Container with Sample Orders")

    count = 50
    info(f"Generating {count} dummy orders…")
    orders = generate_orders(count)

    client = get_client(preferred_regions=[config.PRIMARY_REGION])
    container = get_container(client)

    sub_banner("Inserting orders")
    inserted = 0
    for order in orders:
        container.upsert_item(order)
        inserted += 1
        if inserted % 10 == 0:
            info(f"  {inserted}/{count} inserted…")

    success(f"Seeded {inserted} orders successfully!")
    print()

    # Show summary by region
    sub_banner("Seed data summary by region")
    region_counts: dict[str, int] = {}
    for o in orders:
        r = o["sourceRegion"]
        region_counts[r] = region_counts.get(r, 0) + 1

    rows = [[r, c] for r, c in sorted(region_counts.items())]
    print_table(["Region", "Order Count"], rows)
    print()


if __name__ == "__main__":
    main()
