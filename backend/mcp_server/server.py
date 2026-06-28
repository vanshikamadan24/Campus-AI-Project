"""
FastMCP server — HTTP/SSE transport.
The server listens on MCP_SERVER_PORT (default 8001).
The MCP endpoint is available at: http://localhost:8001/mcp
"""

import os
from dotenv import load_dotenv
from fastmcp import FastMCP
from backend.tools.syllabus_parser.extractor import extract_text_from_pdf
from backend.tools.syllabus_parser.parser import parse_syllabus_with_llm
from backend.tools.syllabus_parser.db_handler import save_to_db
from backend.db.database import Base, engine

load_dotenv()

MCP_SERVER_PORT = int(os.getenv("MCP_SERVER_PORT", 8001))

Base.metadata.create_all(bind=engine)

mcp = FastMCP("CampusAI")


@mcp.tool()
def parse_syllabus(pdf_path: str) -> dict:
    """
    Parses a syllabus PDF and stores extracted subject and deadline
    information into the database.

    Args:
        pdf_path: Absolute path to the uploaded syllabus PDF file.

    Returns:
        A dict with status, subject_id, subject_name, deadlines_saved, and full data.
    """
    text = extract_text_from_pdf(pdf_path)
    if not text.strip():
        return {"status": "error", "message": "Could not extract text from PDF"}

    parsed_data = parse_syllabus_with_llm(text)
    if not parsed_data.get("is_syllabus"):
        return {"status": "invalid_syllabus", "message": "upload a valid syllabus curriculum document"}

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
        "data": parsed_data,
    }


# Future tools registered here:
# @mcp.tool()
# def fetch_events(...): ...

# @mcp.tool()
# def generate_study_plan(...): ...

# @mcp.tool()
# def query_database(...): ...

# @mcp.tool()
# def sync_calendar(...): ...


if __name__ == "__main__":
    print(f"Starting CampusAI MCP server on port {MCP_SERVER_PORT}...")
    print(f"MCP endpoint: http://localhost:{MCP_SERVER_PORT}/mcp")
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=MCP_SERVER_PORT,
    )
