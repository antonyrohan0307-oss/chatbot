import sqlite3
import os

DB_PATH = 'food_delivery.db'

def setup_database():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Create tables
    cursor.execute('''
    CREATE TABLE restaurants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        location TEXT NOT NULL,
        cuisine TEXT NOT NULL,
        rating REAL,
        delivery_time INTEGER, -- in minutes
        delivery_charge REAL
    )
    ''')

    cursor.execute('''
    CREATE TABLE menu_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        restaurant_id INTEGER,
        item_name TEXT NOT NULL,
        price REAL NOT NULL,
        is_popular BOOLEAN,
        FOREIGN KEY(restaurant_id) REFERENCES restaurants(id)
    )
    ''')

    cursor.execute('''
    CREATE TABLE offers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        restaurant_id INTEGER,
        description TEXT NOT NULL,
        combo_deal BOOLEAN,
        FOREIGN KEY(restaurant_id) REFERENCES restaurants(id)
    )
    ''')

    # Insert sample data
    restaurants = [
        ('Biryani House', 'Bangalore', 'Indian', 4.5, 40, 50.0),
        ('Pizza Paradise', 'Bangalore', 'Italian', 4.2, 30, 40.0),
        ('Wok This Way', 'Mumbai', 'Chinese', 4.1, 35, 60.0),
        ('Spice Symphony', 'Delhi', 'Indian', 4.8, 45, 0.0),
        ('Burger Point', 'Pune', 'American', 4.0, 25, 30.0),
        ('Sushi Master', 'Bangalore', 'Japanese', 4.7, 50, 80.0)
    ]
    cursor.executemany('INSERT INTO restaurants (name, location, cuisine, rating, delivery_time, delivery_charge) VALUES (?, ?, ?, ?, ?, ?)', restaurants)

    menus = [
        (1, 'Chicken Biryani', 250.0, True),
        (1, 'Mutton Biryani', 350.0, True),
        (1, 'Gulab Jamun', 50.0, False),
        (2, 'Margherita Pizza', 300.0, True),
        (2, 'Pepperoni Pizza', 400.0, True),
        (2, 'Garlic Bread', 150.0, False),
        (3, 'Hakka Noodles', 200.0, True),
        (3, 'Manchurian', 180.0, False),
        (4, 'Butter Chicken', 320.0, True),
        (4, 'Naan', 40.0, False),
        (5, 'Cheese Burger', 120.0, True),
        (5, 'French Fries', 80.0, False),
        (6, 'Salmon Sushi', 450.0, True),
        (6, 'Miso Soup', 150.0, False)
    ]
    cursor.executemany('INSERT INTO menu_items (restaurant_id, item_name, price, is_popular) VALUES (?, ?, ?, ?)', menus)

    offers = [
        (1, '20% off on all Biryanis', False),
        (2, 'Buy 1 Get 1 Free on Pizzas', True),
        (4, 'Free Delivery on orders above 500', False),
        (5, 'Burger + Fries Combo for 150', True)
    ]
    cursor.executemany('INSERT INTO offers (restaurant_id, description, combo_deal) VALUES (?, ?, ?)', offers)

    conn.commit()
    conn.close()
    print("Database setup complete.")

if __name__ == "__main__":
    setup_database()
