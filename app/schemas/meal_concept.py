from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class MealConceptRequest(BaseModel):
    """Request to generate meal concepts (Phase 1)"""
    vibe: Optional[str] = Field(default="balanced", description="Overall vibe: balanced, healthy, comfort, etc.")
    num_concepts: Optional[int] = Field(default=7, ge=1, le=14, description="Number of concepts to generate")
    must_include_categories: Optional[List[str]] = Field(default=None, description="General categories to include: chicken, pasta, etc.")
    avoid_categories: Optional[List[str]] = Field(default=None, description="General categories to avoid")
    prefer_quick_meals: Optional[bool] = Field(default=False, description="Prefer quick meals over prep meals")


class MealConceptBase(BaseModel):
    """Base meal concept data"""
    name: str
    description: str
    meal_yield: str
    protein: str
    carb: Optional[str] = None
    vegetables: List[str]
    prep_time: int
    cost_per_serving: str
    calories_per_serving: int
    protein_grams: int
    carb_grams: int
    fat_grams: int
    complexity: str


class MealConceptResponse(MealConceptBase):
    """Meal concept response with metadata"""
    id: str
    user_id: str
    status: str
    created_at: datetime
    recipe_id: Optional[str] = None
    
    class Config:
        from_attributes = True


class MealConceptApproval(BaseModel):
    """Approve or reject a concept"""
    concept_id: str
    approved: bool


class DetailedRecipeRequest(BaseModel):
    """Request to generate detailed recipes from approved concepts (Phase 2)"""
    concept_ids: List[str] = Field(description="List of approved concept IDs")
    budget_cap: Optional[float] = Field(default=None, description="Total budget cap in dollars")
    reduce_by_pantry: Optional[bool] = Field(default=True, description="Reduce shopping list by pantry items")
    substitution_preferences: Optional[dict] = Field(default=None, description="Substitution preferences")
