from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.utils.auth0 import verify_token # Your "Gatekeeper"
from app.models.user import User

async def get_current_user(
    token_payload: dict = Depends(verify_token),
    db: Session = Depends(get_db)
) -> User:
    """
    Get or create current user from database based on Auth0 token.
    This runs on almost every authenticated endpoint.
    """
    user_id = token_payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User ID (sub) not found in token"
        )
        
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        # User's first login. Create them in our DB.
        # Try multiple places to get email
        email = token_payload.get("email")
        if not email:
            # Try custom namespace
            email = token_payload.get("https://pantheon.app/email")
        if not email:
            # Last resort: generate from user_id
            email = f"{user_id.replace('|', '-')}@pantheon.app"
        
        print(f"Creating new user: {user_id} with email: {email}")
        
        user = User(
            id=user_id, # Use Auth0 'sub' as our primary key
            email=email
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    
    return user