"""
API routes for meal concept generation (Phase 1).

This handles high-level concept generation before detailed recipe creation.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.dependencies import get_db, get_current_user
from app.models import User, MealConceptDraft
from app.schemas.meal_concept import (
    MealConceptRequest,
    MealConceptResponse,
    MealConceptApproval
)
from app.services.meal_concept_generator import MealConceptGenerator
from app.config import get_settings

router = APIRouter(prefix="/meal-concepts", tags=["meal-concepts"])
settings = get_settings()


@router.post("/generate", response_model=List[MealConceptResponse])
async def generate_concepts(
    request: MealConceptRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    **Phase 1: Generate high-level meal concepts**
    
    This endpoint generates broad meal ideas without detailed ingredients.
    Users can approve/reject before moving to Phase 2 (detailed planning).
    
    - **vibe**: Overall meal vibe (balanced, healthy, comfort, etc.)
    - **num_concepts**: Number of concepts to generate (1-14)
    - **must_include_categories**: General ingredients to include
    - **avoid_categories**: General ingredients to avoid
    - **prefer_quick_meals**: Prefer quick meals over batch prep
    """
    generator = MealConceptGenerator(db, settings.anthropic_api_key)
    
    try:
        concepts = await generator.generate_concepts(current_user, request)
        return concepts
    except Exception as e:
        print(f"Error generating concepts: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate meal concepts: {str(e)}"
        )


@router.get("/", response_model=List[MealConceptResponse])
async def list_concepts(
    status_filter: str = "pending",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    **List user's meal concepts by status**
    
    - **status_filter**: Filter by status (pending, approved, rejected)
    
    Returns all meal concepts for the current user with the specified status.
    """
    concepts = db.query(MealConceptDraft).filter(
        MealConceptDraft.user_id == current_user.id,
        MealConceptDraft.status == status_filter
    ).order_by(MealConceptDraft.created_at.desc()).all()
    
    return concepts


@router.get("/{concept_id}", response_model=MealConceptResponse)
async def get_concept(
    concept_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    **Get a specific meal concept by ID**
    
    Returns detailed information about a single meal concept.
    """
    concept = db.query(MealConceptDraft).filter(
        MealConceptDraft.id == concept_id,
        MealConceptDraft.user_id == current_user.id
    ).first()
    
    if not concept:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meal concept not found"
        )
    
    return concept


@router.patch("/{concept_id}/approve", response_model=MealConceptResponse)
async def approve_concept(
    concept_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    **Approve a concept to move to Phase 2**
    
    Mark a meal concept as approved. Approved concepts can then be
    converted to detailed recipes with exact ingredients.
    """
    concept = db.query(MealConceptDraft).filter(
        MealConceptDraft.id == concept_id,
        MealConceptDraft.user_id == current_user.id
    ).first()
    
    if not concept:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meal concept not found"
        )
    
    concept.status = "approved"
    db.commit()
    db.refresh(concept)
    
    return concept


@router.patch("/{concept_id}/reject", response_model=MealConceptResponse)
async def reject_concept(
    concept_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    **Reject a concept**
    
    Mark a meal concept as rejected. Rejected concepts won't be
    converted to detailed recipes.
    """
    concept = db.query(MealConceptDraft).filter(
        MealConceptDraft.id == concept_id,
        MealConceptDraft.user_id == current_user.id
    ).first()
    
    if not concept:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meal concept not found"
        )
    
    concept.status = "rejected"
    db.commit()
    db.refresh(concept)
    
    return concept


@router.delete("/{concept_id}")
async def delete_concept(
    concept_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    **Delete a meal concept**
    
    Permanently delete a meal concept. This cannot be undone.
    """
    concept = db.query(MealConceptDraft).filter(
        MealConceptDraft.id == concept_id,
        MealConceptDraft.user_id == current_user.id
    ).first()
    
    if not concept:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meal concept not found"
        )
    
    db.delete(concept)
    db.commit()
    
    return {"message": "Meal concept deleted successfully"}


@router.post("/batch-approve")
async def batch_approve_concepts(
    approvals: List[MealConceptApproval],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    **Batch approve or reject multiple concepts**
    
    Approve or reject multiple meal concepts in one request.
    Useful for quickly processing a list of generated concepts.
    """
    results = []
    
    for approval in approvals:
        concept = db.query(MealConceptDraft).filter(
            MealConceptDraft.id == approval.concept_id,
            MealConceptDraft.user_id == current_user.id
        ).first()
        
        if concept:
            concept.status = "approved" if approval.approved else "rejected"
            results.append({
                "concept_id": concept.id,
                "status": concept.status
            })
    
    db.commit()
    
    return {
        "message": f"Processed {len(results)} concepts",
        "results": results
    }
