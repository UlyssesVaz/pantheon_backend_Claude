"""
Phase 2: Shopping List Generator

Generates smart shopping lists from recipes with:
- Ingredient aggregation
- Pantry deduction
- Dietary substitutions
- Budget optimization
"""

import uuid
from typing import List, Dict, Optional
from collections import defaultdict
from datetime import datetime
from sqlalchemy.orm import Session

from app.models import User, Recipe, PantryItem, ShoppingList, ShoppingListItem


class ShoppingListGenerator:
    """
    Generate smart shopping lists from recipes.
    
    Features:
    - Aggregates ingredients across multiple recipes
    - Reduces quantities by pantry stock
    - Applies dietary substitutions
    - Optimizes for budget caps
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    async def generate_shopping_list(
        self,
        user: User,
        recipe_ids: List[str],
        reduce_by_pantry: bool = True,
        budget_cap: Optional[float] = None
    ) -> ShoppingList:
        """
        Generate shopping list from recipes.
        
        Args:
            user: User object
            recipe_ids: List of recipe IDs to shop for
            reduce_by_pantry: Whether to reduce by pantry items
            budget_cap: Optional budget cap in dollars
            
        Returns:
            ShoppingList with all items
        """
        
        # Get recipes
        recipes = self._get_recipes(recipe_ids)
        
        if not recipes:
            raise ValueError("No recipes found")
        
        # Aggregate ingredients from all recipes
        aggregated_items = self._aggregate_ingredients(recipes)
        
        # Reduce by pantry if requested
        if reduce_by_pantry:
            pantry_items = self._get_pantry_items(user)
            aggregated_items, pantry_savings = self._reduce_by_pantry(
                aggregated_items,
                pantry_items
            )
        else:
            pantry_savings = 0
        
        # Apply dietary substitutions
        aggregated_items = self._apply_substitutions(aggregated_items, user)
        
        # Apply budget cap if specified
        if budget_cap:
            aggregated_items = self._apply_budget_cap(aggregated_items, budget_cap)
        
        # Create shopping list
        shopping_list = self._create_shopping_list(
            user,
            aggregated_items,
            reduce_by_pantry,
            budget_cap,
            pantry_savings
        )
        
        return shopping_list
    
    def _get_recipes(self, recipe_ids: List[str]) -> List[Recipe]:
        """Get recipes by IDs."""
        return self.db.query(Recipe).filter(
            Recipe.id.in_(recipe_ids)
        ).all()
    
    def _get_pantry_items(self, user: User) -> List[PantryItem]:
        """Get user's pantry items."""
        return self.db.query(PantryItem).filter(
            PantryItem.user_id == user.id
        ).all()
    
    def _aggregate_ingredients(self, recipes: List[Recipe]) -> List[Dict]:
        """
        Aggregate ingredients across all recipes.
        Combine quantities for same ingredients.
        """
        aggregated = defaultdict(lambda: {
            "quantity": 0,
            "unit": "",
            "category": "",
            "from_recipes": [],
            "estimated_cost": 0
        })
        
        for recipe in recipes:
            for ingredient in recipe.ingredients:
                # Skip pantry items (we only want shopping items)
                if ingredient.get("source") == "pantry":
                    continue
                
                name = ingredient["name"].lower()
                
                # If same unit, add quantities
                if (not aggregated[name]["unit"] or 
                    aggregated[name]["unit"] == ingredient["unit"]):
                    aggregated[name]["quantity"] += ingredient["quantity"]
                    aggregated[name]["unit"] = ingredient["unit"]
                    aggregated[name]["estimated_cost"] += ingredient.get("estimated_cost", 0)
                else:
                    # Different units - keep first occurrence
                    # In production, you'd want unit conversion
                    if not aggregated[name]["unit"]:
                        aggregated[name]["quantity"] = ingredient["quantity"]
                        aggregated[name]["unit"] = ingredient["unit"]
                        aggregated[name]["estimated_cost"] = ingredient.get("estimated_cost", 0)
                
                aggregated[name]["category"] = ingredient.get("category", "other")
                aggregated[name]["from_recipes"].append(recipe.id)
        
        # Convert to list format
        return [
            {
                "name": name,
                "quantity": data["quantity"],
                "unit": data["unit"],
                "category": data["category"],
                "from_recipes": data["from_recipes"],
                "estimated_cost": data["estimated_cost"]
            }
            for name, data in aggregated.items()
        ]
    
    def _reduce_by_pantry(
        self,
        items: List[Dict],
        pantry_items: List[PantryItem]
    ) -> tuple[List[Dict], float]:
        """
        Reduce shopping quantities by pantry stock.
        
        Returns:
            Tuple of (reduced_items, pantry_savings)
        """
        
        # Create pantry lookup
        pantry_lookup = {
            item.name.lower(): {
                "quantity": item.quantity,
                "unit": item.unit
            }
            for item in pantry_items
        }
        
        reduced = []
        pantry_savings = 0
        
        for item in items:
            name_lower = item["name"].lower()
            
            if name_lower in pantry_lookup:
                pantry_item = pantry_lookup[name_lower]
                
                # If same unit, subtract pantry quantity
                if pantry_item["unit"] == item["unit"]:
                    needed = item["quantity"] - pantry_item["quantity"]
                    
                    if needed > 0:
                        # Still need to buy some
                        item["quantity"] = needed
                        item["pantry_deduction"] = pantry_item["quantity"]
                        
                        # Calculate savings
                        cost_per_unit = item["estimated_cost"] / (item["quantity"] + pantry_item["quantity"])
                        pantry_savings += cost_per_unit * pantry_item["quantity"]
                        
                        # Adjust cost for reduced quantity
                        item["estimated_cost"] = cost_per_unit * needed
                        
                        reduced.append(item)
                    else:
                        # Have enough in pantry, don't need to buy
                        pantry_savings += item["estimated_cost"]
                        # Don't add to shopping list
                else:
                    # Different units - can't reduce, keep original
                    reduced.append(item)
            else:
                # Not in pantry
                reduced.append(item)
        
        return reduced, pantry_savings
    
    def _apply_substitutions(
        self,
        items: List[Dict],
        user: User
    ) -> List[Dict]:
        """
        Apply dietary substitutions based on user's food exclusions.
        """
        
        # Substitution rules
        substitution_rules = {
            "gluten": {
                "pasta": "gluten-free pasta",
                "bread": "gluten-free bread",
                "flour": "gluten-free flour",
                "soy sauce": "tamari (gluten-free)"
            },
            "dairy": {
                "milk": "almond milk",
                "cheese": "dairy-free cheese",
                "butter": "vegan butter",
                "yogurt": "coconut yogurt",
                "cream": "coconut cream"
            },
            "eggs": {
                "eggs": "flax eggs (1 tbsp flax meal + 3 tbsp water per egg)"
            }
        }
        
        substituted = []
        
        for item in items:
            original_name = item["name"]
            was_substituted = False
            
            for exclusion in (user.food_exclusions or []):
                if exclusion.lower() in substitution_rules:
                    rules = substitution_rules[exclusion.lower()]
                    
                    for original, replacement in rules.items():
                        if original in item["name"].lower():
                            item["name"] = replacement
                            item["substituted_from"] = original_name
                            item["substitution_reason"] = f"{exclusion} restriction"
                            was_substituted = True
                            break
                
                if was_substituted:
                    break
            
            substituted.append(item)
        
        return substituted
    
    def _apply_budget_cap(
        self,
        items: List[Dict],
        budget_cap: float
    ) -> List[Dict]:
        """
        Remove non-essential items to meet budget cap.
        
        Priority: items used in more recipes = higher priority
        """
        
        # Sort by priority (items used in more recipes = higher priority)
        items_sorted = sorted(
            items,
            key=lambda x: len(x.get("from_recipes", [])),
            reverse=True
        )
        
        # Calculate running total
        running_total = 0
        final_items = []
        removed_items = []
        
        for item in items_sorted:
            item_cost = item.get("estimated_cost", 0)
            
            if running_total + item_cost <= budget_cap:
                final_items.append(item)
                running_total += item_cost
            else:
                # Mark as removed due to budget
                item["removed_reason"] = "budget_cap"
                removed_items.append(item)
        
        # Log what was removed for user info
        if removed_items:
            print(f"Removed {len(removed_items)} items due to budget cap:")
            for item in removed_items:
                print(f"  - {item['name']} (${item['estimated_cost']:.2f})")
        
        return final_items
    
    def _create_shopping_list(
        self,
        user: User,
        items: List[Dict],
        reduce_by_pantry: bool,
        budget_cap: Optional[float],
        pantry_savings: float
    ) -> ShoppingList:
        """
        Create ShoppingList and ShoppingListItems in database.
        """
        
        # Create shopping list
        shopping_list = ShoppingList(
            id=str(uuid.uuid4()),
            user_id=user.id,
            created_at=datetime.utcnow(),
            status="active",
            price_cap=budget_cap,
            reduce_by_pantry=reduce_by_pantry
        )
        
        self.db.add(shopping_list)
        self.db.flush()  # Get the ID
        
        # Create shopping list items
        for item_data in items:
            item = ShoppingListItem(
                id=str(uuid.uuid4()),
                shopping_list_id=shopping_list.id,
                name=item_data["name"],
                quantity=item_data["quantity"],
                unit=item_data["unit"],
                purchased=False,
                category=item_data.get("category"),
                estimated_price=item_data.get("estimated_cost", 0),
                from_recipes=item_data.get("from_recipes", []),
                is_pantry_staple=False,
                substituted_from=item_data.get("substituted_from"),
                substitution_reason=item_data.get("substitution_reason"),
                pantry_deduction=item_data.get("pantry_deduction")
            )
            self.db.add(item)
        
        self.db.commit()
        self.db.refresh(shopping_list)
        
        # Add computed fields
        shopping_list.total_cost = sum(
            item.estimated_price or 0 
            for item in shopping_list.items
        )
        shopping_list.pantry_savings = pantry_savings
        
        return shopping_list
    
    def generate_substitution_suggestions(
        self,
        shopping_list: ShoppingList
    ) -> List[Dict]:
        """
        Generate suggestions for one-off ingredient substitutions.
        
        Example: "You're buying cilantro for just one recipe. Consider
        using parsley instead to avoid waste."
        """
        
        suggestions = []
        
        # Specialty ingredients that might be wasteful for one recipe
        specialty_ingredients = {
            "cilantro": "parsley",
            "fish sauce": "soy sauce + lime",
            "miso paste": "vegetable broth paste",
            "tahini": "almond butter",
            "coconut cream": "heavy cream",
            "lemongrass": "lemon zest + ginger",
            "star anise": "anise extract"
        }
        
        for item in shopping_list.items:
            # If item is only used in 1 recipe
            if len(item.from_recipes) == 1:
                # Check if it's a specialty ingredient
                for specialty, alternative in specialty_ingredients.items():
                    if specialty in item.name.lower():
                        suggestions.append({
                            "item": item.name,
                            "reason": "Only used in one recipe",
                            "alternative": alternative,
                            "savings": "Reduces waste and potentially saves money"
                        })
                        break
        
        return suggestions
