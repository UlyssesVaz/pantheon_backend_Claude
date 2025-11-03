from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class ShoppingListItemBase(BaseModel):
    """Base shopping list item"""
    name: str
    quantity: float
    unit: str
    category: Optional[str] = None
    estimated_price: Optional[float] = None
    from_recipes: List[str] = []
    substituted_from: Optional[str] = None
    substitution_reason: Optional[str] = None
    pantry_deduction: Optional[float] = None


class ShoppingListItemResponse(ShoppingListItemBase):
    """Shopping list item with metadata"""
    id: str
    shopping_list_id: str
    purchased: bool
    is_pantry_staple: bool
    
    class Config:
        from_attributes = True


class ShoppingListBase(BaseModel):
    """Base shopping list"""
    price_cap: Optional[float] = None
    reduce_by_pantry: bool = True
    substitution_preferences: Optional[dict] = None


class ShoppingListResponse(ShoppingListBase):
    """Shopping list with items"""
    id: str
    user_id: str
    week_plan_id: Optional[str] = None
    status: str
    created_at: datetime
    items: List[ShoppingListItemResponse] = []
    
    # Computed fields
    total_cost: Optional[float] = None
    pantry_savings: Optional[float] = None
    
    class Config:
        from_attributes = True


class ShoppingListGenerateRequest(BaseModel):
    """Request to generate shopping list"""
    week_plan_id: Optional[str] = Field(default=None, description="Week plan to generate from")
    recipe_ids: Optional[List[str]] = Field(default=None, description="Or specific recipe IDs")
    budget_cap: Optional[float] = Field(default=None, description="Budget cap in dollars")
    reduce_by_pantry: bool = Field(default=True, description="Reduce by pantry items")


class ShoppingItemUpdateRequest(BaseModel):
    """Update shopping item (mark purchased)"""
    item_id: str
    purchased: bool


class SubstitutionSuggestion(BaseModel):
    """Suggestion for ingredient substitution"""
    item: str
    reason: str
    alternative: str
    savings: str
