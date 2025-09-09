from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import FastAPI, HTTPException, status, Depends
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jwt.exceptions import InvalidTokenError
from passlib.context import CryptContext
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, select

from database import get_db
from models import Artwork, User
from schemas import Token, TokenData, CreateArtRequest, CreateUserRequest, LoginResponse

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SECRET_KEY = ""
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(password: str, hashed_password: str) -> bool:
    return pwd_context.verify(password, hashed_password)

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_user(username: str, db: Session) -> User | None:
    user: User | None = db.exec(select(User).where(User.username == username)).one_or_none()
    return user

async def authenticate_user(username: str, password: str, db: Session = Depends(get_db)) -> User | None:
    user: User = await get_user(username, db)
    if not user:
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user", headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username=payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username)
    except InvalidTokenError:
        raise credentials_exception
    user = get_user(username, db)
    if user is None:
        raise credentials_exception
    return user

async def get_current_active_user(current_user: Annotated[User, Depends(get_current_user)]) -> None:
    if current_user.disabled:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user")
    return current_user

### GET ###

@app.get("/users")
async def get_users_list(db: Session = Depends(get_db)):
    return db.exec(select(User)).all()

@app.get("/users/{username}")
async def get_user(username: str, db: Session = Depends(get_db)) -> User:
    user: User | None = db.get(User, username)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User with username: {username} not found")
    return user

@app.get("/users/me/", response_model=User)
async def read_users_me(current_user: Annotated[User, Depends(get_current_active_user)],) -> User:
    return current_user

#get all art pieces
@app.get("/gallery")
async def get_gallery(db: Session = Depends(get_db)) -> list[Artwork]:
    return db.exec(select(Artwork)).all()

#get individual art piece
@app.get("/gallery/{art_id}")
async def get_artwork(art_id: int, db: Session = Depends(get_db)) -> Artwork:
    artwork: Artwork | None = db.get(Artwork, art_id)
    if artwork is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No artwork with id {art_id} found")
    return artwork


### POST ###

#create a user
@app.post("/users", status_code=status.HTTP_201_CREATED)
async def create_user(new_user: CreateUserRequest, db: Session = Depends(get_db)) -> None:
    hashed_password: str = hash_password(new_user.password)
    user: User = User(**new_user.model_dump(), hashed_password=hashed_password)
    db.add(user)
    db.commit()

#the login form
@app.post("/token")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: Session = Depends(get_db)) -> Token:
    user = await authenticate_user(form_data.username, form_data.password, db)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(data={"sub": user.username}, expires_delta=access_token_expires)
    return Token(access_token=access_token, token_type="bearer")

@app.post("/gallery", status_code=status.HTTP_201_CREATED)
async def create_art(create_art_request: CreateArtRequest, db: Session = Depends(get_db)) -> int:
    artwork: Artwork = Artwork(**create_art_request.model_dump())
    db.add(artwork)
    db.commit()
    db.refresh(artwork)
    return artwork.id

### DELETE ###

@app.delete("/users", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(username: str, db: Session = Depends(get_db)) -> None:
    user: User | None = db.get(User, username)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User with name {username} not found")
    db.delete(user)
    db.commit()
    return None
