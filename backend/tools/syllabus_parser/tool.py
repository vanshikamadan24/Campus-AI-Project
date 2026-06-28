from langchain_core.tools import tool
from pydantic import BaseModel, Field
from backend.db.database import Base, engine
from backend.tools.syllabus_parser.extractor import extract_text_from_pdf
from backend.tools.syllabus_parser.parser import parse_syllabus_with_llm
from backend.tools.syllabus_parser.db_handler import save_to_db

def init_db():
    Base.metadata.create_all(bind=engine)

# input schema — LangGraph uses this to validate tool inputs
class SyllabusParserInput(BaseModel):
    pdf_path: str = Field(description="Full file path to the syllabus PDF to be parsed")

@tool("syllabus_parser_tool", args_schema=SyllabusParserInput, return_direct=False)
def syllabus_parser_tool(pdf_path: str) -> dict:
    """
    Parses a syllabus PDF uploaded by the student.
    Extracts subject name, subject code, credits, and all deadlines
    (assignments, exams, quizzes) and saves them to the database.
    Use this tool when a student uploads a syllabus document.
    """
    init_db()

    text = extract_text_from_pdf(pdf_path)
    if not text.strip():
        return {"status": "error", "message": "Could not extract text from PDF"}

    parsed_data = parse_syllabus_with_llm(text)
    if not parsed_data.get("subject_name"):
        return {"status": "error", "message": "Could not identify subject from syllabus"}

    subject_id = save_to_db(parsed_data)

    return {
        "status": "success",
        "subject_id": subject_id,
        "subject_name": parsed_data["subject_name"],
        "subject_code": parsed_data.get("subject_code"),
        "credits": parsed_data.get("credits"),
        "deadlines_saved": len(parsed_data.get("deadlines", [])),
        "data": parsed_data
    }