"""
API routes for recipe generation (Phase 2).

Handles detailed recipe generation from approved concepts.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.dependencies import get_db, get_current_user
from app.models import User, Recipe
from app.schemas.recipe import (
    RecipeResponse,
    RecipeDetailRequest,
    RecipeDetailResponse
)
from app.services.recipe_detail_generator import RecipeDetailGenerator
from app.services.shopping_list_generator import ShoppingListGenerator
from app.config import get_settings

router = APIRouter(prefix="/recipes", tags=["recipes"])
settings = get_settings()


@router.post("/generate-from-concepts", response_model=RecipeDetailResponse)
async def generate_recipes_from_concepts(
    request: RecipeDetailRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    **Phase 2: Generate detailed recipes from approved concepts**
    
    This endpoint:
    1. Takes approved concept IDs
    2. Generates detailed recipes with exact ingredients
    3. Creates a shopping list
    4. Returns recipes + shopping list + suggestions
    """
    
    try:
        # Generate detailed recipes
        recipe_generator = RecipeDetailGenerator(db, settings.anthropic_api_key)
        
        recipes = await recipe_generator.generate_detailed_recipes(
            current_user,
            request.concept_ids,
            {
                "budget_cap": request.budget_cap,
                "reduce_by_pantry": request.reduce_by_pantry
            }
        )
        
        # Generate shopping list
        shopping_generator = ShoppingListGenerator(db)
        
        recipe_ids = [recipe.id for recipe in recipes]
        shopping_list = await shopping_generator.generate_shopping_list(
            current_user,
            recipe_ids,
            reduce_by_pantry=request.reduce_by_pantry,
            budget_cap=request.budget_cap
        )
        
        # Generate substitution suggestions
        suggestions = shopping_generator.generate_substitution_suggestions(shopping_list)
        
        # Format shopping list
        shopping_list_data = {
            "id": shopping_list.id,
            "total_cost": shopping_list.total_cost,
            "pantry_savings": shopping_list.pantry_savings,
            "items": [
                {
                    "id": item.id,
                    "name": item.name,
                    "quantity": item.quantity,
                    "unit": item.unit,
                    "category": item.category,
                    "estimated_price": item.estimated_price,
                    "from_recipes": item.from_recipes,
                    "substituted_from": item.substituted_from,
                    "substitution_reason": item.substitution_reason,
                    "pantry_deduction": item.pantry_deduction
                }
                for item in shopping_list.items
            ]
        }
        
        return RecipeDetailResponse(
            recipes=recipes,
            shopping_list=shopping_list_data,
            substitution_suggestions=suggestions,
            pantry_savings=shopping_list.pantry_savings or 0
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        print(f"Error generating recipes: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate recipes: {str(e)}"
        )


@router.get("/", response_model=List[RecipeResponse])
async def list_recipes(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all recipes for the current user"""
    recipes = db.query(Recipe).filter(
        Recipe.user_id == current_user.id
    ).order_by(Recipe.created_at.desc()).all()
    
    return recipes


@router.get("/{recipe_id}", response_model=RecipeResponse)
async def get_recipe(
    recipe_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific recipe by ID"""
    recipe = db.query(Recipe).filter(
        Recipe.id == recipe_id,
        Recipe.user_id == current_user.id
    ).first()
    
    if not recipe:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recipe not found"
        )
    
    return recipe


@router.delete("/{recipe_id}")
async def delete_recipe(
    recipe_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a recipe"""
    recipe = db.query(Recipe).filter(
        Recipe.id == recipe_id,
        Recipe.user_id == current_user.id
    ).first()
    
    if not recipe:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recipe not found"
        )
    
    db.delete(recipe)
    db.commit()
    
    return {"message": "Recipe deleted successfully"}
