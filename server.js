const express = require('express');
const sqlite3 = require('sqlite3').verbose();
const natural = require('natural');
const path = require('path');
const fs = require('fs');

const app = express();
app.use(express.json());
app.use(express.static(path.join(__dirname, 'public')));

const DB_PATH = 'food_delivery.db';

if (!fs.existsSync(DB_PATH)) {
    console.error(`Database ${DB_PATH} not found. Please run setup_db.js`);
    process.exit(1);
}

const db = new sqlite3.Database(DB_PATH);

// Setup NLP Intent Classification
const classifier = new natural.BayesClassifier();
const intents = require('./intents.json');

for (const [intent, phrases] of Object.entries(intents)) {
    phrases.forEach(phrase => classifier.addDocument(phrase, intent));
}
classifier.train();

// Helper to query DB as Promise
const fetchSql = (sql, params = []) => {
    return new Promise((resolve, reject) => {
        db.all(sql, params, (err, rows) => {
            if (err) reject(err);
            else resolve(rows);
        });
    });
};

const fetchSqlSingle = (sql, params = []) => {
    return new Promise((resolve, reject) => {
        db.get(sql, params, (err, row) => {
            if (err) reject(err);
            else resolve(row);
        });
    });
};

// Simplified Entity Extraction
async function extractEntity(userInput, entityType) {
    let entity = null;
    const lowerInput = userInput.toLowerCase();
    
    if (entityType === 'location') {
        const rows = await fetchSql("SELECT DISTINCT location FROM restaurants");
        for (let row of rows) {
            if (lowerInput.includes(row.location.toLowerCase())) {
                entity = row.location;
                break;
            }
        }
    } else if (entityType === 'cuisine') {
        const rows = await fetchSql("SELECT DISTINCT cuisine FROM restaurants");
        for (let row of rows) {
            if (lowerInput.includes(row.cuisine.toLowerCase())) {
                entity = row.cuisine;
                break;
            }
        }
    } else if (entityType === 'restaurant') {
        const rows = await fetchSql("SELECT name FROM restaurants");
        for (let row of rows) {
            if (lowerInput.includes(row.name.toLowerCase())) {
                entity = row.name;
                break;
            }
        }
    } else if (entityType === 'item') {
        const rows = await fetchSql("SELECT item_name FROM menu_items");
        for (let row of rows) {
            if (lowerInput.includes(row.item_name.toLowerCase())) {
                entity = row.item_name;
                break;
            }
        }
        if (!entity) {
            for (let row of rows) {
                const words = row.item_name.toLowerCase().split(' ');
                for (let word of words) {
                    if (word.length > 3 && lowerInput.includes(word)) {
                        entity = row.item_name;
                        break;
                    }
                }
                if (entity) break;
            }
        }
    }
    return entity;
}

app.post('/api/chat', async (req, res) => {
    try {
        const userInput = req.body.message;
        if (!userInput) return res.json({ response: "Please say something!" });

        const classifications = classifier.getClassifications(userInput);
        let intent = classifications[0].label;
        const confidence = classifications[0].value;

        // Fallback for very low confidence matches
        if (confidence < 0.0001) {
            intent = "fallback";
        }

        let reply = "I'm sorry, I didn't quite understand that.";

        switch (intent) {
            case "greeting":
                reply = "Hello! I am your Food Delivery Assistant. You can ask me about restaurants, menus, prices, delivery times, and offers.";
                break;

            case "find_restaurant_by_location":
                const loc = await extractEntity(userInput, "location");
                if (loc) {
                    const rows = await fetchSql("SELECT name, cuisine, rating FROM restaurants WHERE location=?", [loc]);
                    if (rows.length) {
                        reply = `Here are the restaurants in ${loc}:<br>`;
                        rows.forEach(r => {
                            reply += `• <b>${r.name}</b> (${r.cuisine} cuisine) | Rating: ${r.rating}⭐<br>`;
                        });
                    } else {
                        reply = `Sorry, I couldn't find any restaurants in ${loc}.`;
                    }
                } else {
                    const rows = await fetchSql("SELECT DISTINCT location FROM restaurants");
                    const locations = rows.map(r => r.location).join(', ');
                    reply = `Could you please specify the location? We currently serve: <b>${locations}</b>`;
                }
                break;

            case "find_restaurant_by_cuisine":
                const cuisine = await extractEntity(userInput, "cuisine");
                if (cuisine) {
                    const rows = await fetchSql("SELECT name, location, rating FROM restaurants WHERE cuisine=?", [cuisine]);
                    if (rows.length) {
                        reply = `Here are some ${cuisine} restaurants:<br>`;
                        rows.forEach(r => {
                            reply += `• <b>${r.name}</b> in ${r.location} | Rating: ${r.rating}⭐<br>`;
                        });
                    } else {
                        reply = `Sorry, I don't have any ${cuisine} restaurants listed.`;
                    }
                } else {
                    const rows = await fetchSql("SELECT DISTINCT cuisine FROM restaurants");
                    const cuisines = rows.map(r => r.cuisine).join(', ');
                    reply = `Which cuisine are you looking for? (e.g., <b>${cuisines}</b>)`;
                }
                break;

            case "get_price":
                const itemPrice = await extractEntity(userInput, "item");
                if (itemPrice) {
                    const rows = await fetchSql("SELECT r.name, m.price FROM menu_items m JOIN restaurants r ON m.restaurant_id = r.id WHERE m.item_name=?", [itemPrice]);
                    if (rows.length) {
                        reply = `The price for ${itemPrice} is:<br>`;
                        rows.forEach(r => {
                            reply += `• ₹${r.price} at <b>${r.name}</b><br>`;
                        });
                    } else {
                        reply = `Sorry, I couldn't find the price for ${itemPrice}.`;
                    }
                } else {
                    reply = "Which item's price would you like to know? (Try 'price of Pizza' or 'Biryani')";
                }
                break;

            case "get_delivery_info":
                const restaurantDel = await extractEntity(userInput, "restaurant");
                if (restaurantDel) {
                    const row = await fetchSqlSingle("SELECT delivery_time, delivery_charge FROM restaurants WHERE name=?", [restaurantDel]);
                    if (row) {
                        reply = `For <b>${restaurantDel}</b>, the estimated delivery time is <b>${row.delivery_time} minutes</b> and delivery charge is <b>₹${row.delivery_charge}</b>.`;
                    } else {
                        reply = "I couldn't find delivery info for that restaurant.";
                    }
                } else {
                    reply = "Which restaurant's delivery info do you want?";
                }
                break;

            case "get_offers":
                const restaurantOff = await extractEntity(userInput, "restaurant");
                if (restaurantOff) {
                    const rows = await fetchSql("SELECT o.description FROM offers o JOIN restaurants r ON o.restaurant_id = r.id WHERE r.name=?", [restaurantOff]);
                    if (rows.length) {
                        reply = `Offers at <b>${restaurantOff}</b>:<br>`;
                        rows.forEach(r => {
                            reply += `• ${r.description}<br>`;
                        });
                    } else {
                        reply = `No ongoing offers at ${restaurantOff} right now.`;
                    }
                } else {
                    const rows = await fetchSql("SELECT r.name, o.description FROM offers o JOIN restaurants r ON o.restaurant_id = r.id");
                    if (rows.length) {
                        reply = "Here are the current offers across all restaurants:<br>";
                        rows.forEach(r => {
                            reply += `• <b>${r.name}</b>: ${r.description}<br>`;
                        });
                    } else {
                        reply = "No active offers right now.";
                    }
                }
                break;

            case "get_menu":
                const restaurantMenu = await extractEntity(userInput, "restaurant");
                if (restaurantMenu) {
                    const rows = await fetchSql("SELECT m.item_name, m.price, m.is_popular FROM menu_items m JOIN restaurants r ON m.restaurant_id = r.id WHERE r.name=?", [restaurantMenu]);
                    if (rows.length) {
                        reply = `Menu for <b>${restaurantMenu}</b>:<br>`;
                        rows.forEach(r => {
                            const pop = r.is_popular ? " <span style='color: #4CAF50; font-weight: bold;'>★ Popular</span>" : "";
                            reply += `• ${r.item_name} (₹${r.price})${pop}<br>`;
                        });
                    } else {
                        reply = `I couldn't find the menu for ${restaurantMenu}.`;
                    }
                } else {
                    reply = "Which restaurant's menu would you like to see?";
                }
                break;

            case "fallback":
                reply = "I'm sorry, I couldn't understand that. Try asking about 'restaurants', 'prices', 'menus', or 'offers'.";
                break;
        }

        res.json({ response: reply });

    } catch (e) {
        console.error(e);
        res.status(500).json({ response: "Internal Server Error" });
    }
});

const PORT = 3000;
app.listen(PORT, () => {
    console.log(`Server is running at http://localhost:${PORT}`);
});
