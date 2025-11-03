from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class IngredientDetail(BaseModel):
    """Detailed ingredient with quantity and source"""
    name: str
    quantity: float
    unit: str
    category: Optional[str] = None
    source: str  # "pantry" or "shopping"
    estimated_cost: Optional[float] = 0


class RecipeBase(BaseModel):
    """Base recipe data"""
    name: str
    cook_time: int
    servings: int
    calories: int
    ingredients: List[dict]
    main_ingredients: List[str]
    instructions: List[str]
    tags: List[str] = []
    cuisine: Optional[str] = None
    prep_complexity: str


class RecipeCreate(RecipeBase):
    """Schema for creating a recipe"""
    pass


class RecipeResponse(RecipeBase):
    """Recipe response with metadata"""
    id: str
    user_id: Optional[str] = None
    generation_method: Optional[str] = None
    created_at: datetime
    created_by: Optional[str] = None
    
    class Config:
        from_attributes = True


class RecipeDetailRequest(BaseModel):
    """Request to generate detailed recipes from concepts (Phase 2)"""
    concept_ids: List[str] = Field(description="List of approved concept IDs")
    budget_cap: Optional[float] = Field(default=None, description="Total budget cap in dollars")
    reduce_by_pantry: bool = Field(default=True, description="Use pantry items when possible")


class RecipeDetailResponse(BaseModel):
    """Response with recipes and shopping list"""
    recipes: List[RecipeResponse]
    shopping_list: dict
    substitution_suggestions: List[dict] = []
    pantry_savings: float = 0

