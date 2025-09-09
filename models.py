from sqlmodel import Field, SQLModel

class Artwork(SQLModel, table=True):
    id: int = Field(primary_key=True)
    img_url: str
    title: str
    description: str | None = None
    author: str

class User(SQLModel, table=True):
    username: str = Field(primary_key=True)
    email: str
    disabled: bool | None = None
    hashed_password: str
    token: str | None = None