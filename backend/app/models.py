from datetime import datetime
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship
import json

class UploadedFile(SQLModel, table=True):
    id: str = Field(primary_key=True)
    filename: str
    file_path: str
    file_size: int
    schema_json: str  # Stores serialized column metadata: {col_name: col_type, ...}
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    sessions: List["ChatSession"] = Relationship(
        back_populates="file", 
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )

class ChatSession(SQLModel, table=True):
    id: str = Field(primary_key=True)
    file_id: str = Field(foreign_key="uploadedfile.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    file: Optional[UploadedFile] = Relationship(back_populates="sessions")
    messages: List["ChatMessage"] = Relationship(back_populates="session", sa_relationship_kwargs={"cascade": "all, delete-orphan"})

class ChatMessage(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: str = Field(foreign_key="chatsession.id")
    role: str  # 'user' or 'assistant'
    content: str
    sql_query: Optional[str] = Field(default=None)
    chart_base64: Optional[str] = Field(default=None)
    query_result_json: Optional[str] = Field(default=None)  # Stores serialized query results
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    session: Optional[ChatSession] = Relationship(back_populates="messages")
