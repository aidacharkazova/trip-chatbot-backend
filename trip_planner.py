import json
from openai import OpenAI
from openai import APIError, APIConnectionError, RateLimitError
from typing import Dict

class TripPlanner:
    """Generate trip plans using OpenAI."""
    
    def __init__(self, api_key: str):
        if not api_key:
            raise ValueError("OpenAI API key is required")
        self.client = OpenAI(api_key=api_key)
    
    def generate_plan(self, user_intent: Dict) -> Dict:
        """
        Generate a complete trip plan using OpenAI.
        All destination selection and planning is done by AI.
        """
        
        # Get language from user intent
        language = user_intent.get('language', 'en')
        
        # Language-specific instructions
        lang_instructions = {
            'az': "MÜHÜM: Bütün cavablar Azərbaycan dilində olmalıdır. Bütün mətn sahələri (destination, country, dailyPlan, accommodation, transport, whyItFits, bestSeason) Azərbaycan dilində yazılmalıdır.",
            'ru': "ВАЖНО: Все ответы должны быть на русском языке. Все текстовые поля (destination, country, dailyPlan, accommodation, transport, whyItFits, bestSeason) должны быть написаны на русском языке.",
            'en': "IMPORTANT: All responses must be in English. All text fields (destination, country, dailyPlan, accommodation, transport, whyItFits, bestSeason) must be written in English."
        }
        
        language_instruction = lang_instructions.get(language, lang_instructions['en'])
        
        system_prompt = f"""You are Triplan's expert trip planning assistant. Your job is to create realistic, detailed trip plans based on user preferences.

{language_instruction}

Rules:
1. Suggest real, popular destinations that match the user's interests
2. Respect the user's budget EXACTLY - create a plan that fits within the budget
3. Create a day-by-day plan with specific, realistic activities
4. Be creative but practical with recommendations
5. Output MUST be valid JSON matching this exact structure:

{{
  "destination": "Destination Name",
  "country": "Country Name",
  "duration": number,
  "budgetEstimate": number,
  "budgetBreakdown": {{
    "accommodation": number,
    "food": number,
    "activities": number,
    "transport": number,
    "miscellaneous": number
  }},
  "dailyPlan": ["Day 1: specific activity description", "Day 2: specific activity description", ...],
  "accommodation": "Type of accommodation",
  "transport": "Transportation method",
  "whyItFits": "Brief explanation of why this destination fits the user's interests",
  "bestSeason": "Best time to visit"
}}

The budgetEstimate should be realistic and close to but not exceed the user's budget. Include accommodation, food, activities, and transport in the estimate. The dailyPlan array must have exactly as many entries as the duration.

The budgetBreakdown should show how the total budget is distributed across categories. All amounts should be in USD. The sum of all breakdown categories should approximately equal budgetEstimate."""
        
        destination_info = ""
        if user_intent.get('destination'):
            destination_info = f"\n- Preferred Destination: {user_intent['destination']}\n\nIf the user specified a destination, create a plan for that specific location. Otherwise, suggest a destination that perfectly matches their criteria."
        else:
            destination_info = "\n\nSuggest a destination that perfectly matches these criteria."
        
        # Format budget display with currency info
        budget_currency = user_intent.get('budgetCurrency', 'USD')
        budget_amount = user_intent['budget']
        
        # Show budget in original currency if available
        if budget_currency and budget_currency != 'USD':
            # Convert back to original currency for display
            conversion_rates = {
                'AZN': 1.7,  # 1 USD = 1.7 AZN
                'EUR': 0.926,  # 1 USD = 0.926 EUR
                'GBP': 0.787,  # 1 USD = 0.787 GBP
                'RUB': 90.9,  # 1 USD = 90.9 RUB
                'TRY': 29.4,  # 1 USD = 29.4 TRY
            }
            rate = conversion_rates.get(budget_currency.upper(), 1.0)
            original_budget = int(budget_amount * rate)
            budget_display = f"{original_budget} {budget_currency} (${budget_amount} USD)"
        else:
            budget_display = f"${budget_amount} USD"
        
        user_prompt = f"""Create a detailed trip plan for:

- Budget: {budget_display}
- Duration: {user_intent['duration']} days
- Interests: {', '.join(user_intent['interests'])}
- Travel Group: {user_intent.get('group', 'not specified')}{destination_info}

Create a day-by-day itinerary. The total estimated cost should be around ${budget_amount} USD (or equivalent in the user's currency).

Return ONLY valid JSON, no additional text or explanation outside the JSON structure."""
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4",  # Use GPT-4 for better planning, or "gpt-3.5-turbo" for cost efficiency
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
            )
            
            content = response.choices[0].message.content.strip()
            
            # Remove markdown code blocks if present
            if content.startswith('```'):
                lines = content.split('\n')
                # Find start and end of code block
                content = '\n'.join([line for line in lines if not line.strip().startswith('```')])
                content = content.strip()
                if content.lower().startswith('json'):
                    content = content[4:].strip()
            
            plan = json.loads(content)
            
            # Validate required fields
            required_fields = ['destination', 'country', 'duration', 'budgetEstimate', 'dailyPlan']
            for field in required_fields:
                if field not in plan:
                    raise ValueError(f"Missing required field: {field}")
            
            # Ensure budgetBreakdown exists, create default if missing
            if 'budgetBreakdown' not in plan:
                budget_total = plan.get('budgetEstimate', user_intent['budget'])
                plan['budgetBreakdown'] = {
                    'accommodation': int(budget_total * 0.4),
                    'food': int(budget_total * 0.3),
                    'activities': int(budget_total * 0.2),
                    'transport': int(budget_total * 0.08),
                    'miscellaneous': int(budget_total * 0.02)
                }
            
            # Ensure duration matches user intent
            plan['duration'] = user_intent['duration']
            
            # Ensure dailyPlan has correct number of days
            language = user_intent.get('language', 'en')
            if len(plan['dailyPlan']) != user_intent['duration']:
                if len(plan['dailyPlan']) < user_intent['duration']:
                    # Extend plan in the appropriate language
                    if language == 'az':
                        default_activity = f"Gün {len(plan['dailyPlan']) + 1}: {plan['destination']} kəşf edin və yerli görməli yerləri ziyarət edin"
                    elif language == 'ru':
                        default_activity = f"День {len(plan['dailyPlan']) + 1}: Исследуйте {plan['destination']} и наслаждайтесь местными достопримечательностями"
                    else:
                        default_activity = f"Day {len(plan['dailyPlan']) + 1}: Explore {plan['destination']} and enjoy local attractions"
                    
                    for i in range(len(plan['dailyPlan']), user_intent['duration']):
                        if language == 'az':
                            plan['dailyPlan'].append(f"Gün {i+1}: {plan['destination']} kəşf edin və yerli görməli yerləri ziyarət edin")
                        elif language == 'ru':
                            plan['dailyPlan'].append(f"День {i+1}: Исследуйте {plan['destination']} и наслаждайтесь местными достопримечательностями")
                        else:
                            plan['dailyPlan'].append(f"Day {i+1}: Explore {plan['destination']} and enjoy local attractions")
                else:
                    # Trim plan
                    plan['dailyPlan'] = plan['dailyPlan'][:user_intent['duration']]
            
            # Validate budget estimate is reasonable
            if plan['budgetEstimate'] > user_intent['budget'] * 1.1:
                plan['budgetEstimate'] = user_intent['budget'] * 0.95  # Adjust to 95% of budget
            
            # Add user intent for reference
            plan['userIntent'] = user_intent
            
            return plan
            
        except RateLimitError as e:
            error_msg = f"OpenAI API rate limit/quota exceeded: {e.message if hasattr(e, 'message') else str(e)}"
            print(f"Trip planning error: {error_msg}")
            raise ValueError(f"OpenAI API quota exceeded. Please check your billing and plan details at https://platform.openai.com/")
        except APIError as e:
            error_msg = f"OpenAI API error: {e.message if hasattr(e, 'message') else str(e)}"
            print(f"Trip planning error: {error_msg}")
            raise ValueError(f"OpenAI API error: {error_msg}")
        except APIConnectionError as e:
            error_msg = f"OpenAI API connection error: {str(e)}"
            print(f"Trip planning error: {error_msg}")
            raise ValueError(f"Failed to connect to OpenAI API. Please check your internet connection.")
        except json.JSONDecodeError as e:
            print(f"JSON parsing error: {e}")
            print(f"Content received: {content[:500]}")
            raise ValueError(f"Failed to parse trip plan response from OpenAI. Please try again.")
        except Exception as e:
            error_msg = f"Unexpected error during trip planning: {str(e)}"
            print(f"Trip planning error: {error_msg}")
            raise ValueError(error_msg)

