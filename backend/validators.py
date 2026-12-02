import re

def validate_sufficiency_response(result):

    if not isinstance(result, dict):
        raise ValueError("Response must be a dictionary.")

    if "sufficient" not in result:
        raise ValueError("Missing sufficient field.")

    if "reason" not in result:
        raise ValueError("Missing reason field.")

    if not isinstance(result["sufficient"], bool):
        raise ValueError("Sufficient must be a boolean.")

    if not isinstance(result["reason"], str):
        raise ValueError("Reason must be a string.")

    if not result["reason"].strip():
        raise ValueError("Reason cannot be empty.")

    return result

def validate_reranking_response(result, total_chunks):

    if not isinstance(result, dict):
        raise ValueError("Response must be a dictionary.")

    if "rankings" not in result:
        raise ValueError("Missing rankings field.")

    rankings = result["rankings"]

    if not isinstance(rankings, list):
        raise ValueError("Rankings must be a list.")

    if len(rankings) != total_chunks:
        raise ValueError("Incorrect number of ranked chunks.")

    seen_chunks = set()

    for item in rankings:

        if not isinstance(item, dict):
            raise ValueError("Ranking item must be a dictionary.")

        if "chunk_number" not in item:
            raise ValueError("Missing chunk number.")

        if "relevance_reason" not in item:
            raise ValueError("Missing relevance reason.")

        number = item["chunk_number"]

        if type(number) is not int:
            raise ValueError("Chunk number must be an integer.")

        if not 1 <= number <= total_chunks:
            raise ValueError("Chunk number is out of range.")

        if number in seen_chunks:
            raise ValueError("Duplicate chunk number.")

        reason = item["relevance_reason"]

        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Invalid relevance reason.")

        seen_chunks.add(number)

    return result

def validate_citations(answer, ranked_chunks):

    selected_chunks = ranked_chunks[:5]

    allowed_pages = {
        int(chunk["page"])
        for chunk in selected_chunks
    }

    
    citation_groups = re.findall(
    r"\bpages?\s+(\d+(?:(?:\s*,\s*(?:(?:and|&)\s*)?|\s+and\s+|\s*&\s*)\d+)*)",
    answer,
    flags=re.IGNORECASE
    )


    cited_pages = set()

    for group in citation_groups:

        numbers = re.findall(r"\d+", group)

        for number in numbers:
            cited_pages.add(int(number))

    invalid_pages = cited_pages - allowed_pages

    return {
        "valid": bool(cited_pages) and not invalid_pages,
        "cited_pages": sorted(cited_pages),
        "allowed_pages": sorted(allowed_pages),
        "invalid_pages": sorted(invalid_pages)
    }



def validate_structured_answer(result, ranked_chunks):

    if not isinstance(result, dict):
        raise ValueError("Answer must be a dictionary.")

    sections = result.get("sections")

    if not isinstance(sections, list):
        raise ValueError("Sections must be a list.")

    if not sections:
        raise ValueError("Answer must contain sections.")

    allowed_pages = {
        int(chunk["page"])
        for chunk in ranked_chunks[:5]
    }

    for index, section in enumerate(sections, start=1):

        if not isinstance(section, dict):
            raise ValueError(
                f"Section {index} must be a dictionary."
            )

        text = section.get("text")

        if not isinstance(text, str) or not text.strip():
            raise ValueError(
                f"Section {index} has invalid text."
            )

        pages = section.get("pages")

        if not isinstance(pages, list) or not pages:
            raise ValueError(
                f"Section {index} must contain citations."
            )

        for page in pages:

            if type(page) is not int:
                raise ValueError(
                    f"Section {index} has an invalid page type."
                )

            if page not in allowed_pages:
                raise ValueError(
                    f"Section {index} cites unavailable page {page}."
                )

        if len(pages) != len(set(pages)):
            raise ValueError(
                f"Section {index} contains duplicate citations."
            )

