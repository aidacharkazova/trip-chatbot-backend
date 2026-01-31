# Trip Planning Chatbot Backend

A Flask-based backend API for an intelligent trip planning chatbot that uses OpenAI to generate personalized trip plans based on user preferences.

## Features

- 🤖 **AI-Powered Intent Extraction**: Automatically extracts budget, interests, duration, and travel group from user messages
- 🗺️ **Intelligent Trip Planning**: Generates detailed day-by-day trip plans with destinations, activities, and budget estimates
- 💰 **Detailed Budget Breakdown**: Shows budget distribution across accommodation, food, activities, transport, and miscellaneous
- 🧳 **Packing List Generator**: Creates personalized packing lists based on destination, duration, and interests
- ⚠️ **Travel Tips & Warnings**: Provides safety tips, visa requirements, cultural notes, and health information
- 🗣️ **Local Phrases**: Learn useful phrases in the destination's local language
- 🌍 **Alternative Destinations**: Get 2-3 alternative destination suggestions matching your preferences
- 💬 **Conversational Flow**: Asks for missing information naturally, one question at a time
- 🌐 **Multi-language Support**: Supports English, Azerbaijani, Russian, and more
- 📊 **Structured JSON Responses**: Returns trip plans in a structured format for easy integration with iOS/Android apps

## API Endpoints

### POST `/chat`

Main chat endpoint for conversation with the chatbot.

**Request:**
```json
{
  "message": "I have a $1500 budget and want adventure and nature",
  "sessionId": "user-session-id", // optional, defaults to "default"
  "includeExtras": false // optional, if true includes packing list, tips, and phrases
}
```

**Response (Question - Missing Info):**
```json
{
  "type": "question",
  "message": "How many days are you planning to travel? 📅",
  "missing": ["duration", "group"],
  "context": {
    "budget": 1500,
    "interests": ["adventure", "nature"],
    "duration": null,
    "group": null
  }
}
```

**Response (Trip Plan):**
```json
{
  "type": "trip_plan",
  "message": "✨ Here's your 6-day trip plan to Kazbegi & Borjomi!",
  "plan": {
    "destination": "Kazbegi & Borjomi",
    "country": "Georgia",
    "duration": 6,
    "budgetEstimate": 1400,
    "budgetBreakdown": {
      "accommodation": 560,
      "food": 420,
      "activities": 280,
      "transport": 112,
      "miscellaneous": 28
    },
    "dailyPlan": [
      "Day 1: Arrival and local exploration",
      "Day 2: Mountain hiking and viewpoints",
      "Day 3: Jeep tour and nature trails",
      "Day 4: National park exploration",
      "Day 5: Relaxation and hot springs",
      "Day 6: Return"
    ],
    "accommodation": "Mountain guesthouse",
    "transport": "Local transfers",
    "whyItFits": "Perfect mix of adventure and nature activities",
    "bestSeason": "Summer-Fall",
    "userIntent": {
      "budget": 1500,
      "interests": ["adventure", "nature"],
      "duration": 6,
      "group": "friends"
    }
  },
  "packingList": { // Only included if includeExtras: true
    "essentials": ["Passport", "Travel documents"],
    "clothing": ["Hiking boots", "Weather-appropriate clothes"],
    "toiletries": ["Sunscreen", "First aid kit"],
    "electronics": ["Camera", "Power bank"],
    "documents": ["Passport", "Travel insurance"],
    "optional": ["Binoculars", "Hiking poles"],
    "tips": "Pack layers for mountain weather"
  },
  "travelTips": { // Only included if includeExtras: true
    "safety": ["Stay on marked trails", "Check weather before hiking"],
    "visaRequirements": "Visa-free for most countries",
    "culturalNotes": ["Respect local customs", "Learn basic Georgian phrases"],
    "health": ["No special vaccinations required"],
    "currency": "Georgian Lari (GEL)",
    "emergencyContacts": ["Emergency: 112", "Tourist police: 032"],
    "warnings": []
  },
  "localPhrases": [ // Only included if includeExtras: true
    {
      "phrase": "გამარჯობა",
      "translation": "Hello",
      "pronunciation": "ga-mar-joh-bah"
    },
    {
      "phrase": "მადლობა",
      "translation": "Thank you",
      "pronunciation": "mad-lo-bah"
    }
  ]
}
```

### POST `/reset`

Reset conversation context for a session.

**Request:**
```json
{
  "sessionId": "user-session-id" // optional
}
```

**Response:**
```json
{
  "status": "reset",
  "message": "Conversation reset successfully"
}
```

### GET `/health`

Health check endpoint.

**Response:**
```json
{
  "status": "ok",
  "service": "trip-chatbot-backend"
}
```

### POST `/packing-list`

Generate a personalized packing list for a trip plan.

**Request:**
```json
{
  "tripPlan": {
    "destination": "Kazbegi",
    "country": "Georgia",
    "duration": 6,
    "bestSeason": "Summer-Fall",
    "dailyPlan": ["Day 1: ...", "Day 2: ..."]
  },
  "userIntent": {
    "interests": ["adventure", "nature"],
    "language": "en"
  }
}
```

**Response:**
```json
{
  "type": "packing_list",
  "packingList": {
    "essentials": ["Passport", "Travel documents", "Money/Cards"],
    "clothing": ["Hiking boots", "Weather-appropriate attire"],
    "toiletries": ["Sunscreen", "First aid kit"],
    "electronics": ["Phone", "Charger", "Camera"],
    "documents": ["Passport", "Visa (if needed)", "Travel insurance"],
    "optional": ["Binoculars"],
    "tips": "Pack light and check weather forecast before departure."
  }
}
```

### POST `/travel-tips`

Get travel tips, warnings, and important information for a destination.

**Request:**
```json
{
  "tripPlan": {
    "destination": "Kazbegi",
    "country": "Georgia",
    "duration": 6
  },
  "userIntent": {
    "group": "friends",
    "language": "en"
  }
}
```

**Response:**
```json
{
  "type": "travel_tips",
  "tips": {
    "safety": ["Stay on marked trails", "Check weather before hiking"],
    "visaRequirements": "Visa-free for most countries",
    "culturalNotes": ["Respect local customs", "Learn basic Georgian phrases"],
    "health": ["No special vaccinations required"],
    "currency": "Georgian Lari (GEL)",
    "emergencyContacts": ["Emergency: 112", "Tourist police: 032"],
    "warnings": []
  }
}
```

### POST `/local-phrases`

Get useful local phrases for a destination.

**Request:**
```json
{
  "tripPlan": {
    "destination": "Kazbegi",
    "country": "Georgia"
  },
  "userIntent": {
    "language": "en"
  }
}
```

**Response:**
```json
{
  "type": "local_phrases",
  "phrases": [
    {
      "phrase": "გამარჯობა",
      "translation": "Hello",
      "pronunciation": "ga-mar-joh-bah"
    },
    {
      "phrase": "მადლობა",
      "translation": "Thank you",
      "pronunciation": "mad-lo-bah"
    }
  ]
}
```

### POST `/alternatives`

Get alternative destination suggestions based on user preferences.

**Request:**
```json
{
  "userIntent": {
    "budget": 1500,
    "budgetCurrency": "USD",
    "duration": 6,
    "interests": ["adventure", "nature"],
    "group": "friends",
    "language": "en"
  },
  "numOptions": 3 // optional, defaults to 3
}
```

**Response:**
```json
{
  "type": "alternatives",
  "alternatives": [
    {
      "destination": "Kazbegi & Borjomi",
      "country": "Georgia",
      "whyItFits": "Perfect for adventure and nature lovers",
      "estimatedBudget": 1400,
      "bestSeason": "Summer-Fall"
    },
    {
      "destination": "Swiss Alps",
      "country": "Switzerland",
      "whyItFits": "Stunning mountain landscapes and hiking trails",
      "estimatedBudget": 1500,
      "bestSeason": "Summer"
    }
  ]
}
```

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file from the example:

```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:

```env
OPENAI_API_KEY=sk-your-actual-api-key-here
```

### 3. Run the Server

```bash
python app.py
```

The server will start on `http://localhost:5001` by default.

### 4. Test the API

Using curl:

```bash
curl -X POST http://localhost:5001/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "I have a $1500 budget and want adventure and nature"}'
```

## Configuration

Environment variables:

- `OPENAI_API_KEY` (required): Your OpenAI API key
- `PORT` (optional): Server port (default: 5000)
- `FLASK_DEBUG` (optional): Enable debug mode (default: False)

## How It Works

1. **Intent Extraction**: When a user sends a message, the backend uses OpenAI to extract:
   - Budget (e.g., "$1500", "1500 dollars")
   - Interests (e.g., "adventure", "nature", "culture")
   - Duration (number of days)
   - Travel group (solo, friends, family, couple)

2. **Information Gathering**: If any critical information is missing, the bot asks for it one question at a time.

3. **Trip Planning**: Once all information is collected, OpenAI generates a complete trip plan including:
   - Destination recommendation
   - Day-by-day itinerary
   - Detailed budget breakdown by category (accommodation, food, activities, transport, miscellaneous)
   - Accommodation and transport suggestions
   - Why this destination fits the user

4. **Additional Features**: The API also provides:
   - **Packing Lists**: Personalized packing recommendations based on destination and activities
   - **Travel Tips**: Safety information, visa requirements, cultural notes, and health tips
   - **Local Phrases**: Useful phrases in the destination's local language with pronunciations
   - **Alternative Destinations**: Get 2-3 alternative suggestions matching your preferences

5. **Response**: The trip plan is returned in a structured JSON format that can be easily rendered in mobile apps. Optionally, you can request additional information like packing lists, travel tips, and local phrases by setting `includeExtras: true` in the chat request.

## Conversation Flow Example

```
User: "I have a $1500 budget and want adventure and nature"
Bot: "How many days are you planning to travel? 📅"

User: "6 days"
Bot: "Are you traveling solo, with friends, or family? 👥"

User: "Friends"
Bot: [Returns complete trip plan with destination, itinerary, etc.]
```

## Integration with iOS App

The backend returns structured JSON that can be easily parsed in Swift:

```swift
struct ChatResponse: Codable {
    let type: String
    let message: String?
    let plan: TripPlan?
    let missing: [String]?
}

struct TripPlan: Codable {
    let destination: String
    let country: String
    let duration: Int
    let budgetEstimate: Double
    let budgetBreakdown: BudgetBreakdown?
    let dailyPlan: [String]
    let accommodation: String
    let transport: String
    let whyItFits: String
    let bestSeason: String
}

struct BudgetBreakdown: Codable {
    let accommodation: Int
    let food: Int
    let activities: Int
    let transport: Int
    let miscellaneous: Int
}

struct PackingList: Codable {
    let essentials: [String]
    let clothing: [String]
    let toiletries: [String]
    let electronics: [String]
    let documents: [String]
    let optional: [String]
    let tips: String
}

struct TravelTips: Codable {
    let safety: [String]
    let visaRequirements: String
    let culturalNotes: [String]
    let health: [String]
    let currency: String
    let emergencyContacts: [String]
    let warnings: [String]
}

struct LocalPhrase: Codable {
    let phrase: String
    let translation: String
    let pronunciation: String
}
```

## Notes

- The conversation context is stored in memory (in `conversations` dictionary). For production, consider using Redis or a database.
- Default model is GPT-4 for trip planning. You can change to `gpt-3.5-turbo` in `trip_planner.py` for cost efficiency.
- The backend uses CORS to allow requests from mobile apps. Adjust CORS settings in `app.py` for production.

## License

MIT

