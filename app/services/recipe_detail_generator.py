"""
Phase 2: Recipe Detail Generator

Converts approved meal concepts into detailed recipes with:
- Exact ingredients with quantities
- Step-by-step instructions
- Nutrition information per serving
- Source tracking (pantry vs shopping)
"""

import anthropic
import json
import uuid
from typing import List, Dict, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from app.models import User, MealConceptDraft, Recipe, PantryItem
from app.schemas.recipe import RecipeDetailRequest, RecipeResponse


class RecipeDetailGenerator:
    """
    Phase 2: Convert approved concepts into detailed recipes.
    
    This is where we get into the "nitty-gritty" details with exact
    ingredients, quantities, and cooking instructions.
    """
    
    def __init__(self, db: Session, anthropic_api_key: str):
        self.db = db
        self.client = anthropic.Anthropic(api_key=anthropic_api_key)
    
    async def generate_detailed_recipes(
        self,
        user: User,
        concept_ids: List[str],
        preferences: Optional[Dict] = None
    ) -> List[Recipe]:
        """
        Convert approved concepts into detailed recipes.
        
        Args:
            user: User object
            concept_ids: List of approved concept IDs
            preferences: Optional preferences (budget, substitutions, etc.)
            
        Returns:
            List of detailed Recipe objects
        """
        
        # Get approved concepts
        concepts = self._get_approved_concepts(concept_ids, user.id)
        
        if not concepts:
            raise ValueError("No approved concepts found")
        
        # Get user's pantry items
        pantry_items = self._get_pantry_items(user)
        
        # Generate detailed recipes from concepts
        detailed_recipes_data = await self._generate_recipe_details(
            concepts,
            user,
            pantry_items,
            preferences or {}
        )
        
        # Store recipes in database
        stored_recipes = self._store_recipes(detailed_recipes_data, user, concepts)
        
        return stored_recipes
    
    def _get_approved_concepts(
        self, 
        concept_ids: List[str], 
        user_id: str
    ) -> List[MealConceptDraft]:
        """Get approved concepts for the user."""
        return self.db.query(MealConceptDraft).filter(
            MealConceptDraft.id.in_(concept_ids),
            MealConceptDraft.user_id == user_id,
            MealConceptDraft.status == "approved"
        ).all()
    
    def _get_pantry_items(self, user: User) -> List[PantryItem]:
        """Get all pantry items for the user."""
        return self.db.query(PantryItem).filter(
            PantryItem.user_id == user.id
        ).all()
    
    async def _generate_recipe_details(
        self,
        concepts: List[MealConceptDraft],
        user: User,
        pantry_items: List[PantryItem],
        preferences: Dict
    ) -> List[Dict]:
        """
        Use Claude to generate DETAILED recipes from approved concepts.
        """
        
        # Build prompt for detailed recipe generation
        prompt = self._build_detailed_recipe_prompt(
            concepts,
            user,
            pantry_items,
            preferences
        )
        
        # Call Claude
        detailed_recipes = await self._call_claude_for_details(prompt)
        
        return detailed_recipes
    
    def _build_detailed_recipe_prompt(
        self,
        concepts: List[MealConceptDraft],
        user: User,
        pantry_items: List[PantryItem],
        preferences: Dict
    ) -> str:
        """
        Build prompt for Phase 2: detailed recipe generation.
        
        Now we need EXACT ingredients and quantities.
        """
        
        # Format concepts
        concepts_text = "\n\n".join([
            f"""Concept {i+1}: {concept.name}
- Description: {concept.description}
- Yield: {concept.meal_yield}
- Protein: {concept.protein}
- Carb: {concept.carb or 'None'}
- Vegetables: {', '.join(concept.vegetables)}
- Target Calories: {concept.calories_per_serving} per serving
- Target Macros: {concept.protein_grams}P / {concept.carb_grams}C / {concept.fat_grams}F
- Prep Time: {concept.prep_time} minutes"""
            for i, concept in enumerate(concepts)
        ])
        
        # Format pantry items
        pantry_text = "\n".join([
            f"- {item.name} ({item.quantity} {item.unit}) - in {item.storage_location}"
            for item in pantry_items
        ]) if pantry_items else "No pantry items available"
        
        # Get dietary restrictions
        exclusions = user.food_exclusions or []
        diet_type = user.primary_diet_type or "No restrictions"
        
        # Get budget
        budget_cap = preferences.get("budget_cap")
        
        prompt = f"""You are creating DETAILED recipes from approved meal concepts.

APPROVED CONCEPTS:
==================
{concepts_text}

USER'S PANTRY:
==============
{pantry_text}

USER CONSTRAINTS:
=================
Diet Type: {diet_type}
Food Exclusions: {', '.join(exclusions) or 'None'}
Budget Cap: ${budget_cap} total (if specified)

TASK:
=====
For each concept, create a DETAILED recipe with:

1. **Exact Ingredients** with quantities:
   - Use pantry items when available (mark as "pantry")
   - For proteins: specify cut/type (e.g., "boneless skinless chicken breast")
   - For produce: specify quantity (e.g., "2 medium bell peppers")
   - Include ALL ingredients, even basics (salt, pepper, olive oil)
   - Provide estimated cost per ingredient

2. **Step-by-Step Instructions**:
   - Clear, numbered cooking steps
   - Include temperatures, times, and techniques
   - Make it easy for beginners to follow

3. **Nutrition Info** (per serving based on meal yield):
   - Calories
   - Protein (g)
   - Carbs (g)
   - Fat (g)

4. **Source Tracking**:
   - Mark each ingredient as "pantry" or "shopping"
   - Pantry items should match what user has (same name)

IMPORTANT RULES:
================
- Respect dietary restrictions strictly (no {', '.join(exclusions) or 'nothing'})
- Use pantry items when possible to save money
- Keep recipes realistic and achievable
- Ensure quantities match the meal yield from concept
- Include cooking times (prep + cook)
- Stay within budget if specified

Return ONLY a valid JSON array (no markdown, no explanation):
[
  {{
    "name": "Chicken & Rice Bowl",
    "servings": 3,
    "prep_time": 15,
    "cook_time": 25,
    "total_time": 40,
    "ingredients": [
      {{
        "name": "boneless skinless chicken breast",
        "quantity": 1.5,
        "unit": "lbs",
        "category": "protein",
        "source": "shopping",
        "estimated_cost": 7.50
      }},
      {{
        "name": "brown rice",
        "quantity": 1.5,
        "unit": "cups",
        "category": "grain",
        "source": "pantry",
        "estimated_cost": 0
      }},
      {{
        "name": "broccoli florets",
        "quantity": 2,
        "unit": "cups",
        "category": "vegetable",
        "source": "shopping",
        "estimated_cost": 3.00
      }},
      {{
        "name": "bell peppers",
        "quantity": 2,
        "unit": "medium",
        "category": "vegetable",
        "source": "shopping",
        "estimated_cost": 2.50
      }},
      {{
        "name": "olive oil",
        "quantity": 2,
        "unit": "tbsp",
        "category": "pantry",
        "source": "pantry",
        "estimated_cost": 0
      }},
      {{
        "name": "garlic powder",
        "quantity": 1,
        "unit": "tsp",
        "category": "pantry",
        "source": "pantry",
        "estimated_cost": 0
      }},
      {{
        "name": "salt",
        "quantity": 1,
        "unit": "tsp",
        "category": "pantry",
        "source": "pantry",
        "estimated_cost": 0
      }},
      {{
        "name": "black pepper",
        "quantity": 0.5,
        "unit": "tsp",
        "category": "pantry",
        "source": "pantry",
        "estimated_cost": 0
      }}
    ],
    "instructions": [
      "Cook brown rice according to package directions (about 20 minutes). Set aside.",
      "While rice cooks, season chicken breast with salt, pepper, and garlic powder on both sides.",
      "Heat 1 tbsp olive oil in a large skillet over medium-high heat.",
      "Add chicken and cook 6-7 minutes per side until internal temperature reaches 165°F. Remove and let rest.",
      "In the same skillet, add remaining 1 tbsp olive oil.",
      "Add broccoli and bell peppers, season with salt and pepper. Sauté 5-7 minutes until tender-crisp.",
      "Slice chicken into strips.",
      "Divide rice into 3 meal prep containers. Top each with sliced chicken and vegetables.",
      "Store in refrigerator for up to 4 days. Reheat in microwave 2-3 minutes when ready to eat."
    ],
    "nutrition_per_serving": {{
      "calories": 450,
      "protein": 35,
      "carbs": 45,
      "fat": 12
    }},
    "tags": ["meal-prep", "high-protein", "balanced"],
    "cuisine": "American",
    "complexity": "prep"
  }}
]
"""
        
        return prompt
    
    async def _call_claude_for_details(self, prompt: str) -> List[Dict]:
        """Call Claude API for detailed recipe generation."""
        
        try:
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4000,
                temperature=0.5,  # Less creative, more precise
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            response_text = message.content[0].text
            
            # Parse JSON
            try:
                if "```json" in response_text:
                    json_str = response_text.split("```json")[1].split("```")[0].strip()
                elif "```" in response_text:
                    json_str = response_text.split("```")[1].split("```")[0].strip()
                else:
                    json_str = response_text.strip()
                
                recipes = json.loads(json_str)
                
                if not isinstance(recipes, list):
                    print(f"Expected list, got: {type(recipes)}")
                    return []
                
                return recipes
                
            except json.JSONDecodeError as e:
                print(f"Failed to parse Claude response: {e}")
                print(f"Response was: {response_text[:500]}")
                return []
                
        except Exception as e:
            print(f"Error calling Claude API: {e}")
            return []
    
    def _store_recipes(
        self,
        detailed_recipes_data: List[Dict],
        user: User,
        concepts: List[MealConceptDraft]
    ) -> List[Recipe]:
        """Store detailed recipes in database and link to concepts."""
        
        stored_recipes = []
        
        # Create mapping of concept names to concepts for linking
        concept_map = {concept.name: concept for concept in concepts}
        
        for recipe_data in detailed_recipes_data:
            try:
                # Extract main ingredients (non-pantry staples)
                main_ingredients = [
                    ing["name"] 
                    for ing in recipe_data["ingredients"]
                    if ing["category"] in ["protein", "grain", "vegetable"] and ing["source"] == "shopping"
                ]
                
                # Calculate total time
                total_time = recipe_data.get("total_time") or (
                    recipe_data.get("prep_time", 0) + recipe_data.get("cook_time", 0)
                )
                
                recipe = Recipe(
                    id=str(uuid.uuid4()),
                    user_id=user.id,
                    name=recipe_data["name"],
                    cook_time=total_time,
                    servings=recipe_data["servings"],
                    calories=recipe_data["nutrition_per_serving"]["calories"],
                    ingredients=recipe_data["ingredients"],
                    main_ingredients=main_ingredients,
                    instructions=recipe_data["instructions"],
                    tags=recipe_data.get("tags", []),
                    cuisine=recipe_data.get("cuisine"),
                    prep_complexity=recipe_data.get("complexity", "prep"),
                    generation_method="ai_generated_phase2",
                    created_at=datetime.utcnow(),
                    created_by=user.id
                )
                
                self.db.add(recipe)
                stored_recipes.append(recipe)
                
                # Link concept to recipe if name matches
                if recipe_data["name"] in concept_map:
                    concept = concept_map[recipe_data["name"]]
                    concept.recipe_id = recipe.id
                
            except KeyError as e:
                print(f"Missing required field in recipe data: {e}")
                continue
        
        self.db.commit()
        
        # Refresh to get relationships
        for recipe in stored_recipes:
            self.db.refresh(recipe)
        
        return stored_recipes
