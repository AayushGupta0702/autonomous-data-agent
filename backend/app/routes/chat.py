import json
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from pydantic import BaseModel
from typing import List, Optional
from app import database, models
from app.services import agent, db_engine, visualizer

router = APIRouter(prefix="/api/chat", tags=["chat"])

# Request models
class SessionCreate(BaseModel):
    file_id: str

class MessageCreate(BaseModel):
    session_id: str
    message: str

# Response models
class ChatMessageResponse(BaseModel):
    id: int
    role: str
    content: str
    sql_query: Optional[str] = None
    chart_base64: Optional[str] = None
    query_result: Optional[List[dict]] = None
    created_at: str

@router.post("/session", response_model=models.ChatSession)
def create_session(
    payload: SessionCreate,
    session: Session = Depends(database.get_session)
):
    # Verify file exists
    uploaded_file = session.get(models.UploadedFile, payload.file_id)
    if not uploaded_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Uploaded file not found."
        )
        
    session_id = uuid.uuid4().hex[:12]
    chat_session = models.ChatSession(
        id=session_id,
        file_id=payload.file_id
    )
    
    session.add(chat_session)
    session.commit()
    session.refresh(chat_session)
    return chat_session

@router.post("/message", response_model=ChatMessageResponse)
def send_message(
    payload: MessageCreate,
    session: Session = Depends(database.get_session)
):
    # 1. Fetch the chat session and file
    chat_session = session.get(models.ChatSession, payload.session_id)
    if not chat_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found."
        )
    
    uploaded_file = chat_session.file
    if not uploaded_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The file associated with this session no longer exists."
        )

    # 2. Get chat history (last 10 messages for context)
    statement = select(models.ChatMessage).where(
        models.ChatMessage.session_id == payload.session_id
    ).order_by(models.ChatMessage.created_at.asc()).limit(10)
    db_history = session.exec(statement).all()
    
    chat_history = [
        {"role": msg.role, "content": msg.content} 
        for msg in db_history
    ]

    # 3. Save User Message
    user_msg = models.ChatMessage(
        session_id=payload.session_id,
        role="user",
        content=payload.message
    )
    session.add(user_msg)
    session.commit()

    # 4. Generate Agent Response using Gemini API
    try:
        schema = json.loads(uploaded_file.schema_json)
        agent_res = agent.generate_agent_response(
            user_message=payload.message,
            schema_metadata=schema,
            chat_history=chat_history
        )
    except Exception as e:
        err_msg = str(e)
        if "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Gemini API rate limit reached. We are automatically retrying with backoff, but you may need to wait 30 seconds before sending your next message."
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI Agent failed: {err_msg}"
        )

    # 5. Handle SQL query execution if requested
    query_results = None
    chart_base64 = None
    assistant_content = agent_res.direct_response or "Here is the query result:"
    
    if agent_res.is_data_query and agent_res.sql_query:
        try:
            # Execute query in DuckDB
            query_results, columns = db_engine.execute_query(
                file_path=uploaded_file.file_path,
                sql_query=agent_res.sql_query
            )
            
            # Save results as new dataset if requested
            if agent_res.save_results_as_new_dataset and query_results:
                try:
                    import os
                    import sqlite3
                    import pandas as pd
                    
                    ext = os.path.splitext(uploaded_file.file_path)[1].lower()
                    df = pd.DataFrame(query_results)
                    
                    if ext == ".csv":
                        df.to_csv(uploaded_file.file_path, index=False)
                    elif ext == ".json":
                        df.to_json(uploaded_file.file_path, orient="records", indent=2)
                    elif ext in [".db", ".sqlite", ".sqlite3"]:
                        sqlite_conn = sqlite3.connect(uploaded_file.file_path)
                        cursor = sqlite_conn.cursor()
                        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
                        tables = cursor.fetchall()
                        first_table = tables[0][0] if tables else "data_table"
                        df.to_sql(first_table, sqlite_conn, if_exists="replace", index=False)
                        sqlite_conn.commit()
                        sqlite_conn.close()
                    else:
                        df.to_json(uploaded_file.file_path, orient="records", indent=2)
                    
                    # Update file registry
                    uploaded_file.file_size = os.path.getsize(uploaded_file.file_path)
                    new_schema = db_engine.infer_schema(uploaded_file.file_path)
                    uploaded_file.schema_json = json.dumps(new_schema)
                    
                    session.add(uploaded_file)
                    session.commit()
                    session.refresh(uploaded_file)
                    
                    assistant_content += "\n\n*(Note: The active dataset has been successfully updated on disk and its schema refreshed for future instructions.)*"
                except Exception as save_err:
                    assistant_content += f"\n\n*(Note: Failed to save the updated dataset: {str(save_err)})*"
            
            # Generate chart if requested
            if agent_res.requires_chart and query_results:
                try:
                    chart_base64 = visualizer.generate_chart(
                        data=query_results,
                        chart_type=agent_res.chart_type or "bar",
                        x_column=agent_res.x_column or columns[0],
                        y_columns=agent_res.y_columns or [columns[1] if len(columns) > 1 else columns[0]],
                        title=agent_res.chart_title
                    )
                except Exception as chart_err:
                    # Don't fail the whole request just because chart generation failed
                    assistant_content += f"\n\n*(Note: Could not generate visualization: {str(chart_err)})*"
                    
        except Exception as sql_err:
            # If the SQL failed, report the error back in chat
            assistant_content = f"Sorry, I wrote an invalid SQL query: {str(sql_err)}\nGenerated SQL: `{agent_res.sql_query}`"
            agent_res.sql_query = None

    # 6. Save Assistant Message to SQLite
    assistant_msg = models.ChatMessage(
        session_id=payload.session_id,
        role="assistant",
        content=assistant_content,
        sql_query=agent_res.sql_query,
        chart_base64=chart_base64,
        query_result_json=json.dumps(query_results) if query_results else None
    )
    
    session.add(assistant_msg)
    session.commit()
    session.refresh(assistant_msg)

    return ChatMessageResponse(
        id=assistant_msg.id,
        role=assistant_msg.role,
        content=assistant_msg.content,
        sql_query=assistant_msg.sql_query,
        chart_base64=assistant_msg.chart_base64,
        query_result=query_results,
        created_at=assistant_msg.created_at.isoformat()
    )

@router.get("/session/{session_id}", response_model=List[ChatMessageResponse])
def get_session_messages(
    session_id: str,
    session: Session = Depends(database.get_session)
):
    chat_session = session.get(models.ChatSession, session_id)
    if not chat_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found."
        )
        
    db_messages = session.exec(
        select(models.ChatMessage)
        .where(models.ChatMessage.session_id == session_id)
        .order_by(models.ChatMessage.created_at.asc())
    ).all()
    
    response_messages = []
    for msg in db_messages:
        query_result = None
        if msg.query_result_json:
            try:
                query_result = json.loads(msg.query_result_json)
            except Exception:
                pass
                
        response_messages.append(
            ChatMessageResponse(
                id=msg.id,
                role=msg.role,
                content=msg.content,
                sql_query=msg.sql_query,
                chart_base64=msg.chart_base64,
                query_result=query_result,
                created_at=msg.created_at.isoformat()
            )
        )
        
    return response_messages

@router.get("/sessions", response_model=List[models.ChatSession])
def list_sessions(session: Session = Depends(database.get_session)):
    sessions = session.exec(select(models.ChatSession).order_by(models.ChatSession.created_at.desc())).all()
    return sessions

@router.delete("/session/{session_id}")
def delete_session(session_id: str, session: Session = Depends(database.get_session)):
    chat_session = session.get(models.ChatSession, session_id)
    if not chat_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found."
        )
    session.delete(chat_session)
    session.commit()
    return {"message": "Chat session deleted successfully", "id": session_id}
