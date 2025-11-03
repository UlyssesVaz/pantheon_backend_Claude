from sqlalchemy import Column, String, DateTime, ForeignKey, ARRAY
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class UserContext(Base):
    """
    Tracks user behavior patterns for intelligent quick start recommendations.
    
    Analyzes when users typically plan, shop, and cook to provide
    context-aware suggestions.
    """
    __tablename__ = "user_contexts"
    
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, unique=True)
    
    # Activity tracking
    last_plan_created = Column(DateTime, nullable=True)
    last_shop_completed = Column(DateTime, nullable=True)
    last_cook_day = Column(DateTime, nullable=True)
    next_planned_cook_day = Column(DateTime, nullable=True)
    
    # Behavioral patterns (learned over time)
    typical_plan_day = Column(String, nullable=True)  # "Sunday"
    typical_shop_day = Column(String, nullable=True)  # "Monday"
    typical_cook_days = Column(ARRAY(String), default=list)  # ["Wednesday", "Sunday"]
    
    # Current state
    current_week_plan_id = Column(String, ForeignKey("week_plans.id"), nullable=True)
    current_shopping_list_id = Column(String, ForeignKey("shopping_lists.id"), nullable=True)
    
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="context")
    current_week_plan = relationship("WeekPlan", foreign_keys=[current_week_plan_id])
    current_shopping_list = relationship("ShoppingList", foreign_keys=[current_shopping_list_id])
