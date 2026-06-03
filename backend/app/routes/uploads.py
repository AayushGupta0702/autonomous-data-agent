import os
import uuid
import json
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, status
from sqlmodel import Session, select
from app import config, database, models
from app.services import db_engine, parser

router = APIRouter(prefix="/api/uploads", tags=["uploads"])

@router.post("", response_model=models.UploadedFile)
async def upload_file(
    file: UploadFile = File(...),
    session: Session = Depends(database.get_session)
):
    # 1. Validate file extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in [".csv", ".json", ".db", ".sqlite", ".sqlite3", ".txt"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Only CSV, JSON, SQLite, and TXT files are allowed."
        )

    # 2. Generate unique ID and target path
    file_id = uuid.uuid4().hex[:12]
    filename = file.filename
    
    # If the file is raw text, we will convert it to a structured JSON file internally
    if ext == ".txt":
        saved_filename = f"{file_id}.json"
    else:
        saved_filename = f"{file_id}{ext}"
        
    file_path = os.path.join(config.UPLOAD_DIR, saved_filename)

    try:
        # Read contents
        contents = await file.read()
        
        # 3. Process unstructured text if applicable
        if ext == ".txt":
            raw_text = contents.decode("utf-8", errors="ignore")
            # Call Gemini to parse and structure the natural language text
            structured_records = parser.structure_text(raw_text)
            # Re-serialize structured records to JSON bytes to write to disk
            contents = json.dumps(structured_records, indent=2).encode("utf-8")
        elif ext == ".csv":
            decoded = False
            # Try common encodings in order of likelihood
            for encoding in ["utf-8-sig", "cp1252", "latin-1"]:
                try:
                    text_content = contents.decode(encoding)
                    # Clean up null bytes if present
                    text_content = text_content.replace("\x00", "")
                    decoded = True
                    break
                except UnicodeDecodeError:
                    continue
            if not decoded:
                # Ultimate fallback
                text_content = contents.decode("utf-8", errors="replace")
                
            # Clean up common Kaggle encoding artifacts
            text_content = text_content.replace("?ÿ", "").replace("ÿ?", "")
            contents = text_content.encode("utf-8")
            
        # Write file content to disk
        with open(file_path, "wb") as f:
            f.write(contents)
            
        file_size = len(contents)
        
        # 4. Infer Schema using DuckDB service
        schema = db_engine.infer_schema(file_path)
        schema_json = json.dumps(schema)
        
        # 5. Save record to SQLite database
        uploaded_file = models.UploadedFile(
            id=file_id,
            filename=filename,
            file_path=file_path,
            file_size=file_size,
            schema_json=schema_json
        )
        
        session.add(uploaded_file)
        session.commit()
        session.refresh(uploaded_file)
        
        return uploaded_file

    except Exception as e:
        # Clean up file if it was created
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process uploaded file: {str(e)}"
        )

@router.get("", response_model=list[models.UploadedFile])
def list_uploaded_files(session: Session = Depends(database.get_session)):
    files = session.exec(select(models.UploadedFile).order_by(models.UploadedFile.uploaded_at.desc())).all()
    return files

@router.get("/{file_id}", response_model=models.UploadedFile)
def get_uploaded_file(file_id: str, session: Session = Depends(database.get_session)):
    uploaded_file = session.get(models.UploadedFile, file_id)
    if not uploaded_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File registry not found."
        )
    return uploaded_file

@router.delete("/{file_id}")
def delete_uploaded_file(file_id: str, session: Session = Depends(database.get_session)):
    uploaded_file = session.get(models.UploadedFile, file_id)
    if not uploaded_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File registry not found."
        )
    
    # Remove physical file
    if os.path.exists(uploaded_file.file_path):
        try:
            os.remove(uploaded_file.file_path)
        except Exception:
            pass # Continue database deletion anyway
            
    try:
        session.delete(uploaded_file)
        session.commit()
    except Exception as e:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database deletion failed: {str(e)}"
        )
    return {"message": "File deleted successfully", "id": file_id}
