from flask import Flask, request, jsonify
from flask.json.provider import DefaultJSONProvider
from flask_cors import CORS
from intent_parser import IntentParser
from trip_planner import TripPlanner
from trip_extras import TripExtras
from typing import Dict
import json
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class UnicodeJSONProvider(DefaultJSONProvider):
    """Custom JSON provider that doesn't escape Unicode characters."""
    def dumps(self, obj, **kwargs):
        kwargs.setdefault('ensure_ascii', False)
        return json.dumps(obj, **kwargs)

app = Flask(__name__)
app.json = UnicodeJSONProvider(app)
CORS(app)

# Initialize services with OpenAI API key
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise ValueError("OPENAI_API_KEY environment variable is required. Please set it in your .env file or environment variables.")

intent_parser = IntentParser(api_key=api_key)
trip_planner = TripPlanner(api_key=api_key)
trip_extras = TripExtras(api_key=api_key)

# Store conversation context (in production, use Redis/Database)
conversations = {}

def get_conversation(session_id: str) -> Dict:
    """Get or create conversation context."""
    if session_id not in conversations:
        conversations[session_id] = {
            'budget': None,
            'budgetCurrency': None,  # Original currency (USD, AZN, EUR, etc.)
            'interests': [],
            'duration': None,
            'group': None,
            'destination': None,  # Optional: city or country
            'language': None,  # Language code (e.g., 'en', 'az', 'ru')
        }
    return conversations[session_id]

def merge_intent(context: Dict, new_intent: Dict) -> Dict:
    """Merge new intent into existing context."""
    if new_intent.get('budget'):
        context['budget'] = new_intent['budget']
    if new_intent.get('budgetCurrency'):
        context['budgetCurrency'] = new_intent['budgetCurrency']
    if new_intent.get('interests'):
        context['interests'].extend(new_intent['interests'])
        context['interests'] = list(set(context['interests']))  # Remove duplicates
    if new_intent.get('duration'):
        context['duration'] = new_intent['duration']
    if new_intent.get('group'):
        context['group'] = new_intent['group']
    if new_intent.get('destination'):
        context['destination'] = new_intent['destination']
    if new_intent.get('language'):
        context['language'] = new_intent['language']
    return context

def ask_missing_info(missing: list, language: str = 'en') -> str:
    """Generate a natural question for missing information in the specified language."""
    questions = {
        'en': {
            'budget': "What's your travel budget? 💰",
            'duration': "How many days are you planning to travel? 📅",
            'group': "Are you traveling solo, with friends, or family? 👥",
            'interests': "What kind of trip are you interested in? (adventure, nature, culture, relaxing) 🌍",
        },
        'az': {  # Azerbaijani
            'budget': "Səyahət büdcəniz nə qədərdir? 💰",
            'duration': "Neçə gün səyahət etməyi planlaşdırırsınız? 📅",
            'group': "Tək, dostlarla, yoxsa ailə ilə səyahət edirsiniz? 👥",
            'interests': "Hansı növ səyahətə marağınız var? (macəra, təbiət, mədəniyyət, rahatlama) 🌍",
        },
        'ru': {  # Russian
            'budget': "Какой у вас бюджет на поездку? 💰",
            'duration': "На сколько дней вы планируете поездку? 📅",
            'group': "Вы путешествуете один, с друзьями или семьей? 👥",
            'interests': "Какой тип поездки вас интересует? (приключения, природа, культура, отдых) 🌍",
        },
    }
    
    # Get questions for the specified language, default to English
    lang_questions = questions.get(language, questions['en'])
    
    # Ask the first missing item
    if missing:
        return lang_questions.get(missing[0], lang_questions.get('interests', "I need more information to plan your trip."))
    return ""

@app.route('/chat', methods=['POST'])
def chat():
    """Main chat endpoint."""
    try:
        data = request.json
        message = data.get('message', '')
        session_id = data.get('sessionId', 'default')
        
        if not message:
            return jsonify({
                'type': 'error',
                'message': 'Message is required'
            }), 400
        
        # Get conversation context
        context = get_conversation(session_id)
        
        # Parse intent from current message using AI
        try:
            parsed_intent = intent_parser.parse(message, context=context)
        except ValueError as e:
            # Handle API errors (quota, connection, etc.)
            return jsonify({
                'type': 'error',
                'message': str(e),
            }), 500
        
        # Merge with existing context
        context = merge_intent(context, parsed_intent)
        conversations[session_id] = context
        
        # Get language from context (default to English if not set)
        language = context.get('language', 'en')
        
        # Check what's still missing
        missing = []
        if not context['budget']:
            missing.append('budget')
        if not context['interests']:
            missing.append('interests')
        if not context['duration']:
            missing.append('duration')
        if not context['group']:
            missing.append('group')
        
        # If information is missing, ask for it in the detected language
        if missing:
            question = ask_missing_info(missing, language=language)
            return jsonify({
                'type': 'question',
                'message': question,
                'missing': missing,
                'context': context
            })
        
        # All information gathered - generate trip plan using AI
        try:
            trip_plan = trip_planner.generate_plan(context)
        except ValueError as e:
            # Handle API errors (quota, connection, etc.)
            return jsonify({
                'type': 'error',
                'message': str(e),
            }), 500
        
        # Get language for final message
        language = context.get('language', 'en')
        
        # Check if user wants extras (packing list, tips, etc.)
        include_extras = data.get('includeExtras', False)
        
        # Prepare response
        response_data = {
            'type': 'trip_plan',
            'plan': trip_plan,
        }
        
        # Optionally generate extras
        if include_extras:
            try:
                response_data['packingList'] = trip_extras.generate_packing_list(trip_plan, context)
                response_data['travelTips'] = trip_extras.get_travel_tips(trip_plan, context)
                response_data['localPhrases'] = trip_extras.get_local_phrases(trip_plan, context)
            except Exception as e:
                print(f"Warning: Could not generate extras: {str(e)}")
                # Continue without extras
        
        # Generate final message in the user's language
        if language == 'az':
            final_message = f"✨ Budur {trip_plan['duration']} günlük səyahət planınız {trip_plan['destination']} üçün!"
        elif language == 'ru':
            final_message = f"✨ Вот ваш {trip_plan['duration']}-дневный план поездки в {trip_plan['destination']}!"
        else:
            final_message = f"✨ Here's your {trip_plan['duration']}-day trip plan to {trip_plan['destination']}!"
        
        response_data['message'] = final_message
        
        # Clear context for next trip planning session
        conversations[session_id] = {
            'budget': None,
            'budgetCurrency': None,
            'interests': [],
            'duration': None,
            'group': None,
            'destination': None,
            'language': None,
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        print(f"Error in chat endpoint: {str(e)}")
        return jsonify({
            'type': 'error',
            'message': f"Sorry, I encountered an error: {str(e)}. Please try again!",
        }), 500

@app.route('/reset', methods=['POST'])
def reset():
    """Reset conversation context."""
    data = request.json or {}
    session_id = data.get('sessionId', 'default')
    if session_id in conversations:
        del conversations[session_id]
    return jsonify({'status': 'reset', 'message': 'Conversation reset successfully'})

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({
        'status': 'ok',
        'service': 'trip-chatbot-backend'
    })

@app.route('/packing-list', methods=['POST'])
def packing_list():
    """Generate packing list for a trip plan."""
    try:
        data = request.json
        trip_plan = data.get('tripPlan')
        user_intent = data.get('userIntent', {})
        
        if not trip_plan:
            return jsonify({
                'type': 'error',
                'message': 'Trip plan is required'
            }), 400
        
        packing_list = trip_extras.generate_packing_list(trip_plan, user_intent)
        
        return jsonify({
            'type': 'packing_list',
            'packingList': packing_list
        })
        
    except Exception as e:
        print(f"Error in packing list endpoint: {str(e)}")
        return jsonify({
            'type': 'error',
            'message': f"Sorry, I encountered an error: {str(e)}. Please try again!",
        }), 500

@app.route('/travel-tips', methods=['POST'])
def travel_tips():
    """Get travel tips and warnings for a destination."""
    try:
        data = request.json
        trip_plan = data.get('tripPlan')
        user_intent = data.get('userIntent', {})
        
        if not trip_plan:
            return jsonify({
                'type': 'error',
                'message': 'Trip plan is required'
            }), 400
        
        tips = trip_extras.get_travel_tips(trip_plan, user_intent)
        
        return jsonify({
            'type': 'travel_tips',
            'tips': tips
        })
        
    except Exception as e:
        print(f"Error in travel tips endpoint: {str(e)}")
        return jsonify({
            'type': 'error',
            'message': f"Sorry, I encountered an error: {str(e)}. Please try again!",
        }), 500

@app.route('/local-phrases', methods=['POST'])
def local_phrases():
    """Get useful local phrases for a destination."""
    try:
        data = request.json
        trip_plan = data.get('tripPlan')
        user_intent = data.get('userIntent', {})
        
        if not trip_plan:
            return jsonify({
                'type': 'error',
                'message': 'Trip plan is required'
            }), 400
        
        phrases = trip_extras.get_local_phrases(trip_plan, user_intent)
        
        return jsonify({
            'type': 'local_phrases',
            'phrases': phrases
        })
        
    except Exception as e:
        print(f"Error in local phrases endpoint: {str(e)}")
        return jsonify({
            'type': 'error',
            'message': f"Sorry, I encountered an error: {str(e)}. Please try again!",
        }), 500

@app.route('/alternatives', methods=['POST'])
def alternatives():
    """Get alternative destination suggestions."""
    try:
        data = request.json
        user_intent = data.get('userIntent', {})
        num_options = data.get('numOptions', 3)
        
        if not user_intent.get('budget') or not user_intent.get('duration'):
            return jsonify({
                'type': 'error',
                'message': 'Budget and duration are required'
            }), 400
        
        alternatives = trip_extras.get_alternative_destinations(user_intent, num_options)
        
        return jsonify({
            'type': 'alternatives',
            'alternatives': alternatives
        })
        
    except Exception as e:
        print(f"Error in alternatives endpoint: {str(e)}")
        return jsonify({
            'type': 'error',
            'message': f"Sorry, I encountered an error: {str(e)}. Please try again!",
        }), 500

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=os.getenv('FLASK_DEBUG', 'False').lower() == 'true')

