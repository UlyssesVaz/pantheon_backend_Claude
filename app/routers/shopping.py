"""
API routes for shopping lists (Phase 2).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.dependencies import get_db, get_current_user
from app.models import User, ShoppingList, ShoppingListItem
from app.schemas.shopping import (
    ShoppingListResponse,
    ShoppingItemUpdateRequest
)

router = APIRouter(prefix="/shopping", tags=["shopping"])


@router.get("/current", response_model=dict)
async def get_current_shopping_list(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get the current active shopping list"""
    shopping_list = db.query(ShoppingList).filter(
        ShoppingList.user_id == current_user.id,
        ShoppingList.status == "active"
    ).order_by(ShoppingList.created_at.desc()).first()
    
    if not shopping_list:
        return {"message": "No active shopping list"}
    
    return {
        "id": shopping_list.id,
        "total_cost": sum(item.estimated_price or 0 for item in shopping_list.items),
        "items": [
            {
                "id": item.id,
                "name": item.name,
                "quantity": item.quantity,
                "unit": item.unit,
                "purchased": item.purchased,
                "category": item.category,
                "estimated_price": item.estimated_price
            }
            for item in shopping_list.items
        ]
    }


@router.patch("/{list_id}/items/{item_id}")
async def update_shopping_item(
    list_id: str,
    item_id: str,
    update: ShoppingItemUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Mark shopping item as purchased/unpurchased"""
    item = db.query(ShoppingListItem).join(ShoppingList).filter(
        ShoppingListItem.id == item_id,
        ShoppingListItem.shopping_list_id == list_id,
        ShoppingList.user_id == current_user.id
    ).first()
    
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shopping item not found"
        )
    
    item.purchased = update.purchased
    db.commit()
    
    return {"message": "Item updated", "purchased": item.purchased}
