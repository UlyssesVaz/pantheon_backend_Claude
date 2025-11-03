from sqlalchemy import Column, String, Float, Boolean, ARRAY, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class ShoppingList(Base):
    """
    Shopping list generated from approved recipes.
    Includes smart features like pantry reduction and budget optimization.
    """
    __tablename__ = "shopping_lists"
    
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    week_plan_id = Column(String, ForeignKey("week_plans.id"), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String, default="active")  # "active", "completed", "archived"
    
    # Smart features
    price_cap = Column(Float, nullable=True)
    reduce_by_pantry = Column(Boolean, default=True)
    substitution_preferences = Column(JSON, nullable=True)
    # Example: {"gluten_free": true, "prefer_organic": false}
    
    # Relationships
    user = relationship("User", back_populates="shopping_lists")
    week_plan = relationship("WeekPlan")
    items = relationship("ShoppingListItem", back_populates="shopping_list", 
                        cascade="all, delete-orphan")


class ShoppingListItem(Base):
    """
    Individual item in a shopping list.
    Tracks which recipes need it, substitutions, and pantry deductions.
    """
    __tablename__ = "shopping_list_items"
    
    id = Column(String, primary_key=True, index=True)
    shopping_list_id = Column(String, ForeignKey("shopping_lists.id"), nullable=False)
    
    name = Column(String, nullable=False)
    quantity = Column(Float, nullable=False)
    unit = Column(String, nullable=False)
    purchased = Column(Boolean, default=False)
    category = Column(String, nullable=True)  # "protein", "produce", "dairy", etc.
    
    # Price tracking
    estimated_price = Column(Float, nullable=True)
    
    # Traceability
    from_recipes = Column(ARRAY(String), default=list)  # Recipe IDs that need this
    is_pantry_staple = Column(Boolean, default=False)
    
    # Substitutions
    substituted_from = Column(String, nullable=True)  # Original ingredient name
    substitution_reason = Column(String, nullable=True)  # "gluten restriction"
    
    # Pantry deduction tracking
    pantry_deduction = Column(Float, nullable=True)  # Amount already in pantry
    
    # Relationships
    shopping_list = relationship("ShoppingList", back_populates="items")
