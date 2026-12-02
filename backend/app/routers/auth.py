from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import admin_only, any_user
from ..models import User
from ..schemas import RegisterIn, TokenOut, UserOut
from ..security import create_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    # Public registration always makes an analyst; only an admin can promote.
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    user = User(email=email, password_hash=hash_password(body.password), role="analyst")
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenOut)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == form.username.lower()))
    if not user or not verify_password(form.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    return TokenOut(access_token=create_token(user.id, user.role), role=user.role)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(any_user)):
    return user


@router.get("/users", response_model=list[UserOut], dependencies=[Depends(admin_only)])
def list_users(db: Session = Depends(get_db)):
    return db.scalars(select(User).order_by(User.id)).all()


@router.put("/users/{user_id}/role", response_model=UserOut)
def set_role(user_id: int, role: str, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    if role not in ("admin", "analyst"):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "role must be admin or analyst")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if user.role == "admin" and role != "admin" and db.scalar(select(func.count()).select_from(User).where(User.role == "admin")) == 1:
        raise HTTPException(status.HTTP_409_CONFLICT, "Cannot demote the last admin")
    user.role = role
    db.commit()
    db.refresh(user)
    return user
