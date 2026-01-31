from openai import OpenAI
from openai import APIError, APIConnectionError, RateLimitError
import json
from typing import Dict, Optional

class IntentParser:
    """Extract trip planning intent using OpenAI."""
    
    def __init__(self, api_key: str):
        if not api_key:
            raise ValueError("OpenAI API key is required")
        self.client = OpenAI(api_key=api_key)
    
    @staticmethod
    def convert_to_usd(amount: float, currency: str) -> int:
        """Convert amount from various currencies to USD."""
        conversion_rates = {
            'USD': 1.0,
            'AZN': 0.588,  # 1 AZN ≈ 0.588 USD (1 USD ≈ 1.7 AZN)
            'EUR': 1.08,
            'GBP': 1.27,
            'RUB': 0.011,
            'TRY': 0.034,
        }
        rate = conversion_rates.get(currency.upper(), 1.0)
        return int(amount * rate)
    
    def parse(self, message: str, context: Dict = None) -> Dict:
        """Extract intent from user message using OpenAI."""
        
        context_str = ""
        if context:
            context_str = f"\nCurrent context: Budget={context.get('budget')}, Duration={context.get('duration')}, Interests={context.get('interests')}, Group={context.get('group')}, Destination={context.get('destination')}, Language={context.get('language')}"
        
        system_prompt = """You are an intent extraction assistant. Extract trip planning information from user messages.

IMPORTANT: Detect the language of the user's message. Common language codes:
- "en" for English
- "az" for Azerbaijani
- "ru" for Russian
- "tr" for Turkish
- Use ISO 639-1 language codes for other languages

Return a JSON object with:
- budget: integer (extract ONLY the NUMBER from the user's message. DO NOT convert currencies. If user says "2500 AZN", return 2500. If user says "$1500", return 1500. Just extract the number as-is.)
- budgetCurrency: string (detect the currency code from the message: "USD" for dollar/USD, "AZN" for azn/manat, "EUR" for eur/euro, "GBP" for gbp/pound, "RUB" for rub/ruble, "TRY" for try/lira. Default to "USD" if not specified.)
- interests: array of strings (extract keywords like "adventure", "nature", "culture", "relaxing", "hiking", "beach", "mountain", etc. in English regardless of input language)
- duration: integer (number of days)
- group: string (one of: "solo", "friends", "family", "couple", or null if not mentioned)
- destination: string (city name like "Paris", "Tokyo", "New York" or country name like "Japan", "France", "Italy", or null if not mentioned)
- language: string (detect the language code from the message, e.g., "en", "az", "ru", "tr")

IMPORTANT: Do NOT convert the budget amount. Just extract the number and currency. Currency conversion will be handled separately.

Examples:
- "2500 AZN" or "2500 manat" → budget: 2500, budgetCurrency: "AZN"
- "1500 dollar" or "$1500" or "1500 USD" → budget: 1500, budgetCurrency: "USD"
- "2000 EUR" → budget: 2000, budgetCurrency: "EUR"

If currency is not specified, assume USD. Only extract information explicitly mentioned in the message. Return null for missing fields. Return only valid JSON, no additional text."""
        
        user_prompt = f"""Extract trip planning information from: "{message}"{context_str}

Return only valid JSON with keys: budget, budgetCurrency, interests, duration, group, destination, language"""
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,
            )
            
            content = response.choices[0].message.content.strip()
            
            # Remove markdown if present
            if content.startswith('```'):
                lines = content.split('\n')
                # Remove code block markers
                content = '\n'.join([line for line in lines if not line.strip().startswith('```')])
                content = content.strip()
                if content.lower().startswith('json'):
                    content = content[4:].strip()
            
            parsed = json.loads(content)
            
            # Get budget and currency from AI response
            budget_amount = parsed.get('budget')
            budget_currency = parsed.get('budgetCurrency', 'USD')
            
            # Always convert to USD if currency is specified and not USD
            # We do this ourselves to ensure accuracy, regardless of what AI returned
            if budget_amount and budget_currency and budget_currency.upper() != 'USD':
                # Store original amount before conversion
                original_amount = budget_amount
                # Convert to USD using our conversion function
                budget_amount = self.convert_to_usd(original_amount, budget_currency.upper())
                # Keep the original currency for display purposes
                # budget_currency stays as is (AZN, EUR, etc.)
            
            # Ensure proper types and structure
            result = {
                'budget': int(budget_amount) if budget_amount else None,
                'budgetCurrency': budget_currency if budget_currency else 'USD',
                'interests': parsed.get('interests', []) or [],
                'duration': int(parsed['duration']) if parsed.get('duration') else None,
                'group': parsed.get('group') if parsed.get('group') else None,
                'destination': parsed.get('destination') if parsed.get('destination') else None,
                'language': parsed.get('language', 'en'),  # Default to English if not detected
            }
            
            return result
            
        except RateLimitError as e:
            error_msg = f"OpenAI API rate limit/quota exceeded: {e.message if hasattr(e, 'message') else str(e)}"
            print(f"Intent parsing error: {error_msg}")
            raise ValueError(f"OpenAI API quota exceeded. Please check your billing and plan details at https://platform.openai.com/")
        except APIError as e:
            error_msg = f"OpenAI API error: {e.message if hasattr(e, 'message') else str(e)}"
            print(f"Intent parsing error: {error_msg}")
            raise ValueError(f"OpenAI API error: {error_msg}")
        except APIConnectionError as e:
            error_msg = f"OpenAI API connection error: {str(e)}"
            print(f"Intent parsing error: {error_msg}")
            raise ValueError(f"Failed to connect to OpenAI API. Please check your internet connection.")
        except json.JSONDecodeError as e:
            print(f"JSON parsing error: {e}")
            print(f"Content received: {content[:200]}")
            # Fallback to empty intent
            return {
                'budget': None,
                'budgetCurrency': None,
                'interests': [],
                'duration': None,
                'group': None,
                'destination': None,
                'language': 'en',  # Default to English on error
            }
        except Exception as e:
            error_msg = f"Unexpected error during intent parsing: {str(e)}"
            print(f"Intent parsing error: {error_msg}")
            # Re-raise to let the app handle it
            raise ValueError(error_msg)
    
    def get_missing_info(self, intent: Dict) -> list:
        """Determine what information is still missing."""
        missing = []
        
        if not intent.get('budget'):
            missing.append('budget')
        if not intent.get('interests'):
            missing.append('interests')
        if not intent.get('duration'):
            missing.append('duration')
        if not intent.get('group'):
            missing.append('group')
        
        return missing

