def get_syllabus_parse_prompt(chunk: str) -> str:
    return f"""
    Extract the following from this syllabus text chunk and return a valid JSON object:

    1. Subject name
    2. Subject code (if available, else null)
    3. Credits (if available, else null)
    4. All deadlines including assignments, exams, and quizzes with their dates

    Return ONLY this JSON format, nothing else:
    {{
        "subject_name": "...",
        "subject_code": "...",
        "credits": 0,
        "deadlines": [
            {{
                "title": "...",
                "date": "YYYY-MM-DD",
                "type": "assignment | exam | quiz"
            }}
        ]
    }}

    Rules:
    - If you cannot find something, return null for that field
    - Return empty list for deadlines if none found
    - If a date is missing or unclear, skip that deadline entirely
    - Date must always be in YYYY-MM-DD format

    Syllabus text chunk:
    {chunk}
    """