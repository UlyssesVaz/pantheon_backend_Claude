from sqlalchemy import Column, String, Integer, Float, ARRAY, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class MealConceptDraft(Base):
    """
    Phase 1: High-level meal concepts before detailed recipe generation.
    
    Users approve/reject concepts before investing in detailed planning.
    """
    __tablename__ = "meal_concept_drafts"
    
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    
    # High-level concept info
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)
    meal_yield = Column(String, nullable=False)  # "2-3 meals", "4 servings"
    
    # Components (general categories)
    protein = Column(String, nullable=False)
    carb = Column(String, nullable=True)
    vegetables = Column(ARRAY(String), nullable=False, default=list)
    
    # Estimates
    prep_time = Column(Integer, nullable=False)  # minutes
    cost_per_serving = Column(String, nullable=False)  # "$", "$$", "$$$"
    calories_per_serving = Column(Integer, nullable=False)
    protein_grams = Column(Integer, nullable=False)
    carb_grams = Column(Integer, nullable=False)
    fat_grams = Column(Integer, nullable=False)
    
    # Metadata
    complexity = Column(String, nullable=False)  # "quick" or "prep"
    status = Column(String, default="pending")  # "pending", "approved", "rejected"
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # If approved, links to the detailed recipe created in Phase 2
    recipe_id = Column(String, ForeignKey("recipes.id"), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="meal_concepts")
    recipe = relationship("Recipe", foreign_keys=[recipe_id])
