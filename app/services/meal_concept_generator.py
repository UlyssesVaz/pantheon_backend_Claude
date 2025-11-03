"""
Phase 1: Meal Concept Generator

Generates high-level meal concepts (no detailed ingredients yet).
This allows users to approve/reject before investing in detailed planning.
"""

import anthropic
import json
import uuid
from typing import List, Dict, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from app.models import User, MealConceptDraft
from app.schemas.meal_concept import MealConceptRequest


class MealConceptGenerator:
    """
    Phase 1: Generate high-level meal concepts without detailed ingredients.
    
    This keeps the AI focused on creativity, nutrition, and feasibility
    rather than getting bogged down in exact measurements.
    """
    
    def __init__(self, db: Session, anthropic_api_key: str):
        self.db = db
        self.client = anthropic.Anthropic(api_key=anthropic_api_key)
    
    async def generate_concepts(
        self,
        user: User,
        request: MealConceptRequest
    ) -> List[MealConceptDraft]:
        """
        Generate 5-10 meal concepts based on user constraints.
        
        Args:
            user: User object with profile info
            request: Contains preferences, constraints, number of concepts needed
            
        Returns:
            List of high-level meal concepts (no detailed ingredients yet)
        """
        
        # Gather user context
        context = self._gather_user_context(user)
        
        # Build Phase 1 prompt (high-level only)
        prompt = self._build_concept_prompt(user, context, request)
        
        # Call Claude for concepts
        concepts_data = await self._call_claude_for_concepts(prompt, request.num_concepts or 7)
        
        # Store concepts (not full recipes yet)
        stored_concepts = self._store_concepts(concepts_data, user)
        
        return stored_concepts
    
    def _gather_user_context(self, user: User) -> Dict:
        """Gather all relevant user data for concept generation."""
        
        # Get nutrition targets (if user has set them)
        # For MVP, we'll use defaults based on activity level
        nutrition_targets = self._estimate_nutrition_targets(user)
        
        return {
            "nutrition_targets": nutrition_targets,
            "budget_level": user.budget or "moderate",
            "prep_time": user.typical_prep_time or 30,
            "diet_type": user.primary_diet_type,
            "exclusions": user.food_exclusions or [],
            "activity_level": user.activity_level or "moderate",
            "meal_layout": user.meal_layout or "breakfast-lunch-dinner"
        }
    
    def _estimate_nutrition_targets(self, user: User) -> Dict:
        """
        Estimate nutrition targets based on user profile.
        
        This is a simple estimation. In production, you'd want a more
        sophisticated calculation.
        """
        # Base calories by activity level
        base_calories = {
            "sedentary": 1800,
            "light": 2000,
            "moderate": 2200,
            "very-active": 2500,
            "athlete": 2800
        }
        
        calories = base_calories.get(user.activity_level or "moderate", 2000)
        
        # Adjust for goals (simplified)
        if user.goals:
            if "lose-weight" in user.goals:
                calories -= 300
            elif "gain-muscle" in user.goals:
                calories += 300
        
        # Macro split (simplified: 30% protein, 40% carbs, 30% fat)
        protein_grams = int((calories * 0.30) / 4)  # 4 cal per gram
        carb_grams = int((calories * 0.40) / 4)
        fat_grams = int((calories * 0.30) / 9)  # 9 cal per gram
        
        return {
            "calories": calories,
            "protein": protein_grams,
            "carbs": carb_grams,
            "fat": fat_grams
        }
    
    def _build_concept_prompt(
        self,
        user: User,
        context: Dict,
        request: MealConceptRequest
    ) -> str:
        """
        Build a prompt focused on HIGH-LEVEL meal concepts only.
        
        Key: Don't ask for detailed ingredients yet. Just the concept.
        """
        
        must_include = ', '.join(request.must_include_categories or []) or 'None'
        avoid = ', '.join(request.avoid_categories or []) or 'None'
        
        prompt = f"""You are an expert meal planner creating HIGH-LEVEL meal concepts (not detailed recipes).

USER CONSTRAINTS:
==================
Nutrition Targets:
- Daily Calories: {context['nutrition_targets']['calories']}
- Protein: {context['nutrition_targets']['protein']}g
- Carbs: {context['nutrition_targets']['carbs']}g
- Fat: {context['nutrition_targets']['fat']}g

Budget: {context['budget_level']} (low/moderate/flexible)
Time Available: {context['prep_time']} minutes per meal prep session
Diet Type: {context['diet_type'] or 'No restrictions'}
Food Exclusions: {', '.join(context['exclusions']) or 'None'}
Activity Level: {context['activity_level']}
Meal Layout: {context['meal_layout']}

USER PREFERENCES:
=================
Vibe: {request.vibe or 'balanced'}
Number of Concepts Needed: {request.num_concepts or 7}
Must Include (general): {must_include}
Avoid (general): {avoid}
Prefer Quick Meals: {request.prefer_quick_meals or False}

TASK:
=====
Generate {request.num_concepts or 7} SIMPLE, HIGH-LEVEL meal concepts.

For each concept, provide:
1. **name**: Simple, descriptive meal name
2. **description**: 1-2 sentence overview
3. **meal_yield**: How many meals (e.g., "2-3 meals" or "4 servings")
4. **protein**: General category (chicken, beef, tofu, fish, eggs)
5. **carb**: General category (rice, pasta, potatoes, quinoa) - can be null for low-carb
6. **vegetables**: Array of general categories (["broccoli", "peppers", "spinach"])
7. **prep_time**: Total minutes (cooking + prep)
8. **cost_per_serving**: "$" (cheap), "$$" (moderate), or "$$$" (expensive)
9. **calories_per_serving**: Approximate calories
10. **protein_grams**: Approximate protein per serving
11. **carb_grams**: Approximate carbs per serving
12. **fat_grams**: Approximate fat per serving
13. **complexity**: "quick" (under 30min) or "prep" (batch cooking)

IMPORTANT GUIDELINES:
=====================
- Keep it SIMPLE - most people want easy meals
- Ensure variety (different proteins, cooking methods, cuisines)
- Balance quick meals with prep meals (unless user prefers quick)
- Keep within budget and time constraints
- Aim for meals that yield 2-4 servings (ideal for meal prep)
- Nutrition should be balanced across the day
- NO detailed ingredients or measurements yet - that's Phase 2!
- Respect dietary restrictions strictly

Return ONLY a valid JSON array (no markdown, no explanation):
[
  {{
    "name": "Chicken & Rice Bowl",
    "description": "Simple grilled chicken over seasoned rice with roasted vegetables",
    "meal_yield": "3 meals",
    "protein": "Chicken Breast",
    "carb": "Brown Rice",
    "vegetables": ["Broccoli", "Bell Peppers"],
    "prep_time": 40,
    "cost_per_serving": "$$",
    "calories_per_serving": 450,
    "protein_grams": 35,
    "carb_grams": 45,
    "fat_grams": 12,
    "complexity": "prep"
  }}
]
"""
        
        return prompt
    
    async def _call_claude_for_concepts(
        self, 
        prompt: str,
        num_concepts: int
    ) -> List[Dict]:
        """Call Claude API for high-level meal concepts."""
        
        try:
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=3000,
                temperature=0.7,  # Allow some creativity
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            # Extract JSON from response
            response_text = message.content[0].text
            
            # Parse JSON
            try:
                # Claude sometimes wraps in markdown
                if "```json" in response_text:
                    json_str = response_text.split("```json")[1].split("```")[0].strip()
                elif "```" in response_text:
                    json_str = response_text.split("```")[1].split("```")[0].strip()
                else:
                    json_str = response_text.strip()
                
                concepts = json.loads(json_str)
                
                # Validate we got a list
                if not isinstance(concepts, list):
                    print(f"Expected list, got: {type(concepts)}")
                    return []
                
                return concepts
                
            except json.JSONDecodeError as e:
                print(f"Failed to parse Claude response: {e}")
                print(f"Response was: {response_text[:500]}")
                return []
                
        except Exception as e:
            print(f"Error calling Claude API: {e}")
            return []
    
    def _store_concepts(
        self,
        concepts_data: List[Dict],
        user: User
    ) -> List[MealConceptDraft]:
        """
        Store meal concepts (not full recipes) in database.
        
        These are pending approval before Phase 2 (detailed planning).
        """
        stored_concepts = []
        
        for concept_data in concepts_data:
            try:
                concept = MealConceptDraft(
                    id=str(uuid.uuid4()),
                    user_id=user.id,
                    name=concept_data["name"],
                    description=concept_data["description"],
                    meal_yield=concept_data["meal_yield"],
                    protein=concept_data["protein"],
                    carb=concept_data.get("carb"),  # Can be None
                    vegetables=concept_data["vegetables"],
                    prep_time=concept_data["prep_time"],
                    cost_per_serving=concept_data["cost_per_serving"],
                    calories_per_serving=concept_data["calories_per_serving"],
                    protein_grams=concept_data["protein_grams"],
                    carb_grams=concept_data["carb_grams"],
                    fat_grams=concept_data["fat_grams"],
                    complexity=concept_data["complexity"],
                    status="pending",
                    created_at=datetime.utcnow()
                )
                
                self.db.add(concept)
                stored_concepts.append(concept)
                
            except KeyError as e:
                print(f"Missing required field in concept data: {e}")
                continue
        
        self.db.commit()
        
        # Refresh to get relationships
        for concept in stored_concepts:
            self.db.refresh(concept)
        
        return stored_concepts
