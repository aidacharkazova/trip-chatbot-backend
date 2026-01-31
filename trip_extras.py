import json
from openai import OpenAI
from openai import APIError, APIConnectionError, RateLimitError
from typing import Dict, List

class TripExtras:
    """Additional trip planning features like packing lists, travel tips, etc."""
    
    def __init__(self, api_key: str):
        if not api_key:
            raise ValueError("OpenAI API key is required")
        self.client = OpenAI(api_key=api_key)
    
    def generate_packing_list(self, trip_plan: Dict, user_intent: Dict) -> Dict:
        """Generate a packing list based on destination, duration, and interests."""
        language = user_intent.get('language', 'en')
        
        lang_instructions = {
            'az': "MÜHÜM: Bütün cavablar Azərbaycan dilində olmalıdır.",
            'ru': "ВАЖНО: Все ответы должны быть на русском языке.",
            'en': "IMPORTANT: All responses must be in English."
        }
        
        language_instruction = lang_instructions.get(language, lang_instructions['en'])
        
        system_prompt = f"""You are a travel packing expert. Generate a comprehensive packing list based on the trip details.

{language_instruction}

Return a JSON object with this structure:
{{
  "essentials": ["item1", "item2", ...],
  "clothing": ["item1", "item2", ...],
  "toiletries": ["item1", "item2", ...],
  "electronics": ["item1", "item2", ...],
  "documents": ["item1", "item2", ...],
  "optional": ["item1", "item2", ...],
  "tips": "Brief packing tips in the user's language"
}}

Consider the destination climate, duration, and activities when creating the list."""
        
        user_prompt = f"""Create a packing list for:
- Destination: {trip_plan.get('destination', 'Unknown')}, {trip_plan.get('country', 'Unknown')}
- Duration: {trip_plan.get('duration', 0)} days
- Interests: {', '.join(user_intent.get('interests', []))}
- Best Season: {trip_plan.get('bestSeason', 'Not specified')}
- Activities: {', '.join(trip_plan.get('dailyPlan', [])[:3])}...

Return ONLY valid JSON, no additional text."""
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.5,
            )
            
            content = response.choices[0].message.content.strip()
            
            if content.startswith('```'):
                lines = content.split('\n')
                content = '\n'.join([line for line in lines if not line.strip().startswith('```')])
                content = content.strip()
                if content.lower().startswith('json'):
                    content = content[4:].strip()
            
            packing_list = json.loads(content)
            return packing_list
            
        except Exception as e:
            print(f"Error generating packing list: {str(e)}")
            # Return default packing list
            return {
                "essentials": ["Passport", "Travel documents", "Money/Cards"],
                "clothing": ["Comfortable clothes", "Weather-appropriate attire"],
                "toiletries": ["Toothbrush", "Toothpaste", "Shampoo"],
                "electronics": ["Phone", "Charger", "Camera"],
                "documents": ["Passport", "Visa (if needed)", "Travel insurance"],
                "optional": [],
                "tips": "Pack light and check weather forecast before departure."
            }
    
    def get_travel_tips(self, trip_plan: Dict, user_intent: Dict) -> Dict:
        """Get travel tips, warnings, and important information for the destination."""
        language = user_intent.get('language', 'en')
        
        lang_instructions = {
            'az': "MÜHÜM: Bütün cavablar Azərbaycan dilində olmalıdır.",
            'ru': "ВАЖНО: Все ответы должны быть на русском языке.",
            'en': "IMPORTANT: All responses must be in English."
        }
        
        language_instruction = lang_instructions.get(language, lang_instructions['en'])
        
        system_prompt = f"""You are a travel safety and information expert. Provide important travel tips and warnings.

{language_instruction}

Return a JSON object with this structure:
{{
  "safety": ["tip1", "tip2", ...],
  "visaRequirements": "Information about visa requirements",
  "culturalNotes": ["note1", "note2", ...],
  "health": ["tip1", "tip2", ...],
  "currency": "Local currency and payment information",
  "emergencyContacts": ["contact1", "contact2", ...],
  "warnings": ["warning1", "warning2", ...]
}}"""
        
        user_prompt = f"""Provide travel tips for:
- Destination: {trip_plan.get('destination', 'Unknown')}, {trip_plan.get('country', 'Unknown')}
- Duration: {trip_plan.get('duration', 0)} days
- Travel Group: {user_intent.get('group', 'not specified')}

Return ONLY valid JSON, no additional text."""
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.5,
            )
            
            content = response.choices[0].message.content.strip()
            
            if content.startswith('```'):
                lines = content.split('\n')
                content = '\n'.join([line for line in lines if not line.strip().startswith('```')])
                content = content.strip()
                if content.lower().startswith('json'):
                    content = content[4:].strip()
            
            tips = json.loads(content)
            return tips
            
        except Exception as e:
            print(f"Error generating travel tips: {str(e)}")
            return {
                "safety": ["Keep copies of important documents", "Stay aware of your surroundings"],
                "visaRequirements": "Check visa requirements before travel",
                "culturalNotes": ["Respect local customs", "Learn basic local phrases"],
                "health": ["Check vaccination requirements", "Bring necessary medications"],
                "currency": "Check local currency exchange rates",
                "emergencyContacts": ["Local embassy", "Emergency services: 112"],
                "warnings": []
            }
    
    def get_local_phrases(self, trip_plan: Dict, user_intent: Dict) -> List[Dict]:
        """Get useful local phrases for the destination."""
        language = user_intent.get('language', 'en')
        
        lang_instructions = {
            'az': "MÜHÜM: Bütün cavablar Azərbaycan dilində olmalıdır. Phrases bölməsində yerli dil ifadələri və Azərbaycan dilində tərcümələri göstərin.",
            'ru': "ВАЖНО: Все ответы должны быть на русском языке. В разделе phrases покажите фразы на местном языке и их переводы на русский.",
            'en': "IMPORTANT: All responses must be in English. In the phrases section, show local language phrases and their English translations."
        }
        
        language_instruction = lang_instructions.get(language, lang_instructions['en'])
        
        system_prompt = f"""You are a language learning assistant. Provide useful phrases for travelers.

{language_instruction}

Return a JSON array with this structure:
[
  {{"phrase": "Local language phrase", "translation": "Translation in user's language", "pronunciation": "Phonetic pronunciation"}},
  ...
]

Include essential phrases like: Hello, Thank you, Please, Excuse me, Where is..., How much, Help, etc."""
        
        user_prompt = f"""Provide useful local phrases for travelers to:
- Destination: {trip_plan.get('destination', 'Unknown')}, {trip_plan.get('country', 'Unknown')}
- User's language: {language}

Return ONLY valid JSON array, no additional text."""
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.5,
            )
            
            content = response.choices[0].message.content.strip()
            
            if content.startswith('```'):
                lines = content.split('\n')
                content = '\n'.join([line for line in lines if not line.strip().startswith('```')])
                content = content.strip()
                if content.lower().startswith('json'):
                    content = content[4:].strip()
            
            phrases = json.loads(content)
            return phrases if isinstance(phrases, list) else []
            
        except Exception as e:
            print(f"Error generating local phrases: {str(e)}")
            return [
                {"phrase": "Hello", "translation": "Hello", "pronunciation": "heh-LOH"},
                {"phrase": "Thank you", "translation": "Thank you", "pronunciation": "THANK yoo"}
            ]
    
    def get_alternative_destinations(self, user_intent: Dict, num_options: int = 3) -> List[Dict]:
        """Get alternative destination suggestions based on user preferences."""
        language = user_intent.get('language', 'en')
        
        lang_instructions = {
            'az': "MÜHÜM: Bütün cavablar Azərbaycan dilində olmalıdır.",
            'ru': "ВАЖНО: Все ответы должны быть на русском языке.",
            'en': "IMPORTANT: All responses must be in English."
        }
        
        language_instruction = lang_instructions.get(language, lang_instructions['en'])
        
        system_prompt = f"""You are a travel destination expert. Suggest alternative destinations that match user preferences.

{language_instruction}

Return a JSON array with {num_options} destinations, each with this structure:
{{
  "destination": "Destination Name",
  "country": "Country Name",
  "whyItFits": "Brief explanation",
  "estimatedBudget": number,
  "bestSeason": "Best time to visit"
}}"""
        
        budget_currency = user_intent.get('budgetCurrency', 'USD')
        budget_amount = user_intent.get('budget', 0)
        
        if budget_currency and budget_currency != 'USD':
            conversion_rates = {
                'AZN': 1.7,
                'EUR': 0.926,
                'GBP': 0.787,
                'RUB': 90.9,
                'TRY': 29.4,
            }
            rate = conversion_rates.get(budget_currency.upper(), 1.0)
            original_budget = int(budget_amount * rate)
            budget_display = f"{original_budget} {budget_currency} (${budget_amount} USD)"
        else:
            budget_display = f"${budget_amount} USD"
        
        user_prompt = f"""Suggest {num_options} alternative destinations for:
- Budget: {budget_display}
- Duration: {user_intent.get('duration', 0)} days
- Interests: {', '.join(user_intent.get('interests', []))}
- Travel Group: {user_intent.get('group', 'not specified')}

Return ONLY valid JSON array, no additional text."""
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.8,
            )
            
            content = response.choices[0].message.content.strip()
            
            if content.startswith('```'):
                lines = content.split('\n')
                content = '\n'.join([line for line in lines if not line.strip().startswith('```')])
                content = content.strip()
                if content.lower().startswith('json'):
                    content = content[4:].strip()
            
            alternatives = json.loads(content)
            return alternatives if isinstance(alternatives, list) else []
            
        except Exception as e:
            print(f"Error generating alternative destinations: {str(e)}")
            return []
