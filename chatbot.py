import sqlite3
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import warnings
import os

# Suppress scikit-learn warnings for cleaner output
warnings.filterwarnings('ignore')

DB_PATH = 'food_delivery.db'

# Knowledge Base logic configuration
INTENT_DATA = {
    "greeting": [
        "hi", "hello", "hey", "good morning", "good evening", "howdy", "start"
    ],
    "find_restaurant_by_location": [
        "show restaurants in bangalore",
        "available restaurants in pune",
        "find me food in mumbai",
        "restaurants nearby in delhi",
        "where can i eat in bangalore",
        "places to eat in delhi"
    ],
    "find_restaurant_by_cuisine": [
        "i want indian food",
        "show me chinese restaurants",
        "italian cuisine",
        "japanese food",
        "burger places",
        "i am craving american food"
    ],
    "get_price": [
        "what is the price of pizza?",
        "how much is a burger?",
        "cost of biryani",
        "price of french fries",
        "tell me the price for noodles",
        "how much for butter chicken"
    ],
    "get_delivery_info": [
        "delivery time for biryani house",
        "how long will it take for dominos?",
        "delivery charges for pizza paradise",
        "what is the delivery time?",
        "how fast can sushi master deliver?"
    ],
    "get_offers": [
        "which restaurants offer discounts?",
        "any ongoing deals?",
        "show me offers",
        "combo deals",
        "discount available?",
        "are there any special offers"
    ],
    "get_menu": [
        "what is on the menu for biryani house?",
        "menu of pizza paradise",
        "what does sushi master serve?",
        "show me the menu for wok this way"
    ]
}

# Preparing training data for scikit-learn intent model
corpus = []
labels = []
for intent, phrases in INTENT_DATA.items():
    for phrase in phrases:
        corpus.append(phrase)
        labels.append(intent)

# Train the intent matcher using TF-IDF and Cosine Similarity
vectorizer = TfidfVectorizer()
X = vectorizer.fit_transform(corpus)

def predict_intent(user_input):
    user_vec = vectorizer.transform([user_input])
    similarities = cosine_similarity(user_vec, X)
    max_sim = np.max(similarities)
    
    # Heuristic Threshold for un-recognized phrases
    if max_sim < 0.2:  
        return "fallback"
    
    best_match_idx = np.argmax(similarities)
    return labels[best_match_idx]

def extract_entity(user_input, entity_type):
    """
    Extract entity like location, cuisine, restaurant name from input using Knowledge Base
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    entity = None
    if entity_type == "location":
        cursor.execute("SELECT DISTINCT location FROM restaurants")
        locations = [row[0].lower() for row in cursor.fetchall()]
        for loc in locations:
            # Check for substring match or exact match
            if re.search(r'\b' + re.escape(loc) + r'\b', user_input.lower()):
                entity = loc.capitalize()
                break
    elif entity_type == "cuisine":
        cursor.execute("SELECT DISTINCT cuisine FROM restaurants")
        cuisines = [row[0].lower() for row in cursor.fetchall()]
        for cuisine in cuisines:
            if re.search(r'\b' + re.escape(cuisine) + r'\b', user_input.lower()):
                entity = cuisine.capitalize()
                break
    elif entity_type == "restaurant":
        cursor.execute("SELECT name FROM restaurants")
        restaurants = [row[0].lower() for row in cursor.fetchall()]
        for res in restaurants:
            if res in user_input.lower():
                cursor.execute("SELECT name FROM restaurants WHERE LOWER(name)=?", (res,))
                entity = cursor.fetchone()[0]
                break
    elif entity_type == "item":
        # First matching partial or full name 
        # For simplicity, we search parts of words (like "pizza")
        cursor.execute("SELECT item_name FROM menu_items")
        items = [row[0].lower() for row in cursor.fetchall()]
        for item in items:
            # If item like "margherita pizza" and user says "pizza", we should match "margherita pizza" or all pizzas
            # But the user might say "price of margherita pizza"
            if item in user_input.lower():
                cursor.execute("SELECT item_name FROM menu_items WHERE LOWER(item_name)=?", (item,))
                entity = cursor.fetchone()[0]
                break
        
        # Fallback to single word item matching (highly simplified NLP logic for custom offline base)
        if not entity:
            for item in items:
                words = item.split()
                for word in words:
                    if len(word) > 3 and word in user_input.lower():
                        cursor.execute("SELECT item_name FROM menu_items WHERE LOWER(item_name)=?", (item,))
                        entity_result = cursor.fetchone()
                        if entity_result:
                            entity = entity_result[0]
                        break
                if entity:
                    break
    
    conn.close()
    return entity

def handle_query(user_input):
    intent = predict_intent(user_input)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    response = "I'm sorry, I didn't quite understand that."
    
    if intent == "greeting":
        response = "Hello! I am your Food Delivery Assistant. You can ask me about restaurants, menus, prices, delivery times, and offers."
        
    elif intent == "find_restaurant_by_location":
        loc = extract_entity(user_input, "location")
        if loc:
            cursor.execute("SELECT name, cuisine, rating FROM restaurants WHERE location=?", (loc,))
            res = cursor.fetchall()
            if res:
                response = f"Here are the restaurants in {loc}:\n"
                for r in res:
                    response += f" - {r[0]} ({r[1]} cuisine) | Rating: {r[2]}⭐"
            else:
                response = f"Sorry, I couldn't find any restaurants in {loc}."
        else:
            # Fall back to show all locations
            cursor.execute("SELECT DISTINCT location FROM restaurants")
            locations = [row[0] for row in cursor.fetchall()]
            response = f"Could you please specify the location? We currently serve: {', '.join(locations)}"
            
    elif intent == "find_restaurant_by_cuisine":
        cuisine = extract_entity(user_input, "cuisine")
        if cuisine:
            cursor.execute("SELECT name, location, rating FROM restaurants WHERE cuisine=?", (cuisine,))
            res = cursor.fetchall()
            if res:
                response = f"Here are some {cuisine} restaurants:\n"
                for r in res:
                    response += f" - {r[0]} in {r[1]} | Rating: {r[2]}⭐"
            else:
                response = f"Sorry, I don't have any {cuisine} restaurants listed."
        else:
            cursor.execute("SELECT DISTINCT cuisine FROM restaurants")
            cuisines = [row[0] for row in cursor.fetchall()]
            response = f"Which cuisine are you looking for? (e.g., {', '.join(cuisines)})"
            
    elif intent == "get_price":
        item = extract_entity(user_input, "item")
        if item:
            cursor.execute('''SELECT r.name, m.price 
                              FROM menu_items m JOIN restaurants r ON m.restaurant_id = r.id 
                              WHERE m.item_name=?''', (item,))
            res = cursor.fetchall()
            if res:
                response = f"The price for {item} is:\n"
                for r in res:
                    response += f" - ₹{r[1]} at {r[0]}\n"
            else:
                response = f"Sorry, I couldn't find the price for {item}."
        else:
            response = "Which item's price would you like to know? (Try 'price of Pizza' or 'Biryani')"
            
    elif intent == "get_delivery_info":
        restaurant = extract_entity(user_input, "restaurant")
        if restaurant:
            cursor.execute("SELECT delivery_time, delivery_charge FROM restaurants WHERE name=?", (restaurant,))
            res = cursor.fetchone()
            if res:
                response = f"For {restaurant}, the estimated delivery time is {res[0]} minutes and delivery charge is ₹{res[1]}."
            else:
                response = "I couldn't find delivery info for that restaurant."
        else:
            response = "Which restaurant's delivery info do you want?"

    elif intent == "get_offers":
        restaurant = extract_entity(user_input, "restaurant")
        if restaurant:
            cursor.execute('''SELECT o.description FROM offers o 
                              JOIN restaurants r ON o.restaurant_id = r.id 
                              WHERE r.name=?''', (restaurant,))
            res = cursor.fetchall()
            if res:
                response = f"Offers at {restaurant}:\n"
                for r in res:
                    response += f" - {r[0]}\n"
            else:
                response = f"No ongoing offers at {restaurant} right now."
        else:
            cursor.execute('''SELECT r.name, o.description FROM offers o 
                              JOIN restaurants r ON o.restaurant_id = r.id''')
            res = cursor.fetchall()
            if res:
                response = "Here are the current offers across all restaurants:\n"
                for r in res:
                    response += f" - {r[0]}: {r[1]}\n"
            else:
                response = "No active offers right now."

    elif intent == "get_menu":
        restaurant = extract_entity(user_input, "restaurant")
        if restaurant:
            cursor.execute('''SELECT m.item_name, m.price, m.is_popular FROM menu_items m 
                              JOIN restaurants r ON m.restaurant_id = r.id 
                              WHERE r.name=?''', (restaurant,))
            res = cursor.fetchall()
            if res:
                response = f"Menu for {restaurant}:\n"
                for r in res:
                    pop = " ★ Popular" if r[2] else ""
                    response += f" - {r[0]} (₹{r[1]}){pop}\n"
            else:
                response = f"I couldn't find the menu for {restaurant}."
        else:
            response = "Which restaurant's menu would you like to see?"

    elif intent == "fallback":
        response = "I'm sorry, I couldn't understand that. You can ask me about restaurants, menus, prices, delivery times, and offers."

    conn.close()
    return response

def chat():
    print("=====================================================")
    print("Welcome to the Food Delivery Chatbot!")
    print("Ask me anything about foods, restaurants, menus, etc.")
    print("Type 'quit', 'exit', or 'bye' to stop.")
    print("=====================================================")
    
    if not os.path.exists(DB_PATH):
        print(f"Error: Database '{DB_PATH}' not found.")
        print("Please run 'setup_db.py' first to initialize the knowledge base.")
        return

    while True:
        try:
            user_input = input("\nYou: ").strip()
            if user_input.lower() in ['quit', 'exit', 'bye']:
                print("Chatbot: Goodbye! Have a delicious day.")
                break
            
            if not user_input:
                continue

            response = handle_query(user_input)
            print(f"Chatbot: {response}")
        except KeyboardInterrupt:
            print("\nChatbot: Goodbye! Have a delicious day.")
            break
        except Exception as e:
            print(f"\nChatbot: Oops! Something went wrong: {e}")

if __name__ == "__main__":
    chat()
