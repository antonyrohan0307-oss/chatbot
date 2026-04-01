const sqlite3 = require('sqlite3').verbose();
const fs = require('fs');

const DB_PATH = 'food_delivery.db';

if (fs.existsSync(DB_PATH)) {
    fs.unlinkSync(DB_PATH);
}

const db = new sqlite3.Database(DB_PATH, (err) => {
    if (err) {
        console.error(err.message);
    }
    console.log('Connected to the food_delivery database.');
});

db.serialize(() => {
    // Create tables
    db.run(`CREATE TABLE restaurants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        location TEXT NOT NULL,
        cuisine TEXT NOT NULL,
        rating REAL,
        delivery_time INTEGER,
        delivery_charge REAL
    )`);

    db.run(`CREATE TABLE menu_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        restaurant_id INTEGER,
        item_name TEXT NOT NULL,
        price REAL NOT NULL,
        is_popular BOOLEAN,
        FOREIGN KEY(restaurant_id) REFERENCES restaurants(id)
    )`);

    db.run(`CREATE TABLE offers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        restaurant_id INTEGER,
        description TEXT NOT NULL,
        combo_deal BOOLEAN,
        FOREIGN KEY(restaurant_id) REFERENCES restaurants(id)
    )`);

    // Insert sample data
    const insertRestaurant = db.prepare('INSERT INTO restaurants (name, location, cuisine, rating, delivery_time, delivery_charge) VALUES (?, ?, ?, ?, ?, ?)');
    const restaurants = [
        ['Biryani House', 'Bangalore', 'Indian', 4.5, 40, 50.0],
        ['Pizza Paradise', 'Bangalore', 'Italian', 4.2, 30, 40.0],
        ['Wok This Way', 'Mumbai', 'Chinese', 4.1, 35, 60.0],
        ['Spice Symphony', 'Delhi', 'Indian', 4.8, 45, 0.0],
        ['Burger Point', 'Pune', 'American', 4.0, 25, 30.0],
        ['Sushi Master', 'Bangalore', 'Japanese', 4.7, 50, 80.0]
    ];
    restaurants.forEach(r => insertRestaurant.run(r));
    insertRestaurant.finalize();

    const insertMenu = db.prepare('INSERT INTO menu_items (restaurant_id, item_name, price, is_popular) VALUES (?, ?, ?, ?)');
    const menus = [
        [1, 'Chicken Biryani', 250.0, true],
        [1, 'Mutton Biryani', 350.0, true],
        [1, 'Gulab Jamun', 50.0, false],
        [2, 'Margherita Pizza', 300.0, true],
        [2, 'Pepperoni Pizza', 400.0, true],
        [2, 'Garlic Bread', 150.0, false],
        [3, 'Hakka Noodles', 200.0, true],
        [3, 'Manchurian', 180.0, false],
        [4, 'Butter Chicken', 320.0, true],
        [4, 'Naan', 40.0, false],
        [5, 'Cheese Burger', 120.0, true],
        [5, 'French Fries', 80.0, false],
        [6, 'Salmon Sushi', 450.0, true],
        [6, 'Miso Soup', 150.0, false]
    ];
    menus.forEach(m => insertMenu.run(m));
    insertMenu.finalize();

    const insertOffer = db.prepare('INSERT INTO offers (restaurant_id, description, combo_deal) VALUES (?, ?, ?)');
    const offers = [
        [1, '20% off on all Biryanis', false],
        [2, 'Buy 1 Get 1 Free on Pizzas', true],
        [4, 'Free Delivery on orders above 500', false],
        [5, 'Burger + Fries Combo for 150', true]
    ];
    offers.forEach(o => insertOffer.run(o));
    insertOffer.finalize();

    console.log("Database setup complete.");
});

db.close();
