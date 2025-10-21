from fastapi import FastAPI, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import List, Dict
import os
import zipfile
import tempfile

app = FastAPI()

# --- Allow CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],  # 👈 Allow Angular frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Extract zip to temp folder ---
def extract_zip_to_temp(uploaded_zip: UploadFile) -> str:
    temp_dir = tempfile.mkdtemp()
    zip_path = os.path.join(temp_dir, uploaded_zip.filename)

    # Save uploaded file
    with open(zip_path, "wb") as f:
        f.write(uploaded_zip.file.read())

    # Extract contents
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(temp_dir)

    return temp_dir

# --- Search for field names in all files ---
def search_fields_in_files(temp_dir: str, fieldnames: List[str]) -> Dict[str, List[str]]:
    result = {field: [] for field in fieldnames}

    for root, _, files in os.walk(temp_dir):
        for file in files:
            file_path = os.path.join(root, file)

            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                    for field in fieldnames:
                        if field in content:
                            result[field].append(file)
            except Exception:
                continue  # Skip unreadable files

    return result

# --- API Endpoint ---
@app.post("/search-fields")
async def search_fields_api(
    zipfile: UploadFile = File(...),
    fieldnames: str = Form(...)
):
    try:
        field_list = [f.strip() for f in fieldnames.split(",") if f.strip()]
        if not field_list:
            return JSONResponse({"error": "No valid field names provided"}, status_code=400)

        # Extract zip
        temp_dir = extract_zip_to_temp(zipfile)

        # Search fields
        result = search_fields_in_files(temp_dir, field_list)

        return JSONResponse(result)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)
