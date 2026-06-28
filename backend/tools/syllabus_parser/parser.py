import os
from typing import List, Optional
from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv
from backend.tools.syllabus_parser.extractor import chunk_text

load_dotenv()

class SyllabusDeadline(BaseModel):
    title: str = Field(description="Title or description of the deadline")
    date: str = Field(description="Date in YYYY-MM-DD format")
    type: str = Field(description="Type: assignment, exam, or quiz")

class StructuredSyllabus(BaseModel):
    is_syllabus: bool = Field(
        description="True if this text belongs to a course syllabus or curriculum document. Set to False if it is a random text, ebook, receipt, code, or any other document that is not a syllabus/curriculum."
    )
    subject_name: Optional[str] = Field(None, description="Name of the subject or course. Set to None if is_syllabus is False.")
    subject_code: Optional[str] = Field(None, description="Course code e.g. CS101. Set to None if is_syllabus is False.")
    credits: Optional[int] = Field(None, description="Number of credits. Set to None if is_syllabus is False.")
    deadlines: List[SyllabusDeadline] = Field(default_factory=list)

llm = ChatGroq(
    model=os.getenv("GROQ_PARSER_MODEL", "llama-3.3-70b-versatile"),
    temperature=0,
    api_key=os.getenv("GROQ_API_KEY"),
)

prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are an academic assistant that analyzes document text to extract syllabus details. "
        "First, determine if the text is from a course syllabus or curriculum document. Set 'is_syllabus' to True if it is, and False otherwise. "
        "If and only if it is a syllabus, identify the subject name, course code, credits, and all deadlines (assignments, exams, quizzes). "
        "Ensure all deadline dates are correctly extracted in YYYY-MM-DD format. "
        "If a date is unclear or missing, skip that deadline."
    ),
    ("human", "{chunk}")
])

chain = prompt | llm.with_structured_output(StructuredSyllabus)

def parse_chunk_with_llm(chunk: str) -> dict:
    try:
        res = chain.invoke({"chunk": chunk})
        if isinstance(res, StructuredSyllabus):
            return res.model_dump()
        return {"is_syllabus": False, "subject_name": None, "subject_code": None, "credits": None, "deadlines": []}
    except Exception as e:
        print(f"Error parsing chunk: {e}")
        return {"is_syllabus": False, "subject_name": None, "subject_code": None, "credits": None, "deadlines": []}

def merge_parsed_chunks(chunks_data: list[dict]) -> dict:
    merged = {"is_syllabus": False, "subject_name": None, "subject_code": None, "credits": None, "deadlines": []}
    seen_deadlines = set()
    for chunk in chunks_data:
        if chunk.get("is_syllabus"):
            merged["is_syllabus"] = True
        if not merged["subject_name"] and chunk.get("subject_name"):
            merged["subject_name"] = chunk["subject_name"]
        if not merged["subject_code"] and chunk.get("subject_code"):
            merged["subject_code"] = chunk["subject_code"]
        if not merged["credits"] and chunk.get("credits"):
            merged["credits"] = chunk["credits"]
        for deadline in chunk.get("deadlines", []):
            key = (deadline.get("title"), deadline.get("date"))
            if key not in seen_deadlines and deadline.get("date"):
                seen_deadlines.add(key)
                merged["deadlines"].append(deadline)
    return merged

def parse_syllabus_with_llm(text: str) -> dict:
    chunks = chunk_text(text)
    chunks_data = [parse_chunk_with_llm(chunk) for chunk in chunks]
    return merge_parsed_chunks(chunks_data)