# Offline Food Delivery Chatbot 🍔🤖

This is an intelligent, completely offline Rule/ML-based chatbot for a food delivery platform. It answers user queries entirely from a local SQLite database (knowledge base). It uses NLP techniques via `scikit-learn` `TfidfVectorizer` and `cosine_similarity` for robust intent matching, and performs offline entity extraction using the structured data in the database.

It completely complies with the following requirements:
- **No External APIs** (No OpenAI, Google API, etc.)
- **100% Offline Capability**
- **Structured Database:** SQLite 
- **Tech Stack:** Python + scikit-learn

## Pre-requisites
Make sure you have Python 3.7+ installed. 
You can install the required packages using the `requirements.txt` provided.

```bash
pip install -r requirements.txt
```

*(Note: If you receive a "Python was not found" error, you need to install Python from python.org or the Microsoft Store and ensure it's added to your system PATH).*

## Usage Instructions

### Step 1: Initialize the Knowledge Base
Run the setup script. This reads sample data and initializes an offline SQLite database (`food_delivery.db`) with relational data covering:
- Restaurants (Locations, Cuisines, Ratings, Delivery Time & Charge)
- Menu Items (Prices, Popularity)
- Offers & Discounts

```bash
python setup_db.py
```

### Step 2: Start the Chatbot
Run the chatbot CLI program.

```bash
python chatbot.py
```

## Example Queries
You can try asking the chatbot some of these queries:
- **Find Restaurants**: "Show restaurants in Bangalore", "I want Italian food"
- **Menu Items & Pricing**: "What is the price of pizza?", "How much is a burger?", "menu of pizza paradise"
- **Delivery**: "Delivery time for Biryani House", "How fast can sushi master deliver?"
- **Offers**: "Which restaurants offer discounts?", "Any ongoing deals?"

## File Structure
- `setup_db.py` - Sets up the SQLite database and populates it with dummy data.
- `chatbot.py` - Contains the Python AI chatbot using scikit-learn for ML intent classification and DB queries.
- `food_delivery.db` - Auto-generated SQLite local knowledge base.
- `requirements.txt` - Required python packages.
