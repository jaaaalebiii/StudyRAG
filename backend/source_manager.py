
def build_source_map(ranked_chunks, top_k=5):

    if type(top_k) is not int or top_k <= 0:
        raise ValueError("Invalid top_k.")

    source_map = {}

    for index, chunk in enumerate(
        ranked_chunks[:top_k], start=1
    ):

        source_id = f"S{index}"

        source_map[source_id] = {
            **chunk,
            "source_id": source_id
        }

    return source_map


def format_source_context(source_map):

    passages = []

    for source_id, source in source_map.items():

        passages.append(
            f"SOURCE: {source_id}\n"
            f"DOCUMENT: {source['document_name']}\n"
            f"PAGE: {source['page']}\n"
            f"TEXT:\n{source['text']}"
        )

    return "\n\n".join(passages)


def validate_source_answer(result, source_map):

    if not isinstance(result, dict):
        raise ValueError("Invalid answer structure.")

    status = result.get("status")

    sections = result.get("sections")

    if status == "abstained":

        if sections != []:
            raise ValueError("Invalid abstention.")

        return

    if status != "answered":
        raise ValueError("Invalid answer status.")

    if not isinstance(sections, list) or not sections:
        raise ValueError("Answer must contain sections.")

    for index, section in enumerate(sections, start=1):

        if not isinstance(section, dict):
            raise ValueError(
                f"Invalid section {index}."
            )

        text = section.get("text")

        if not isinstance(text, str) or not text.strip():
            raise ValueError(
                f"Invalid text in section {index}."
            )

        source_ids = section.get("source_ids")

        if not isinstance(source_ids, list) or not source_ids:
            raise ValueError(
                f"Missing sources in section {index}."
            )

        for source_id in source_ids:

            if not isinstance(source_id, str):
                raise ValueError("Invalid source ID type.")

            if source_id not in source_map:
                raise ValueError(
                    f"Unknown source ID: {source_id}"
                )

        if len(source_ids) != len(set(source_ids)):
            raise ValueError("Duplicate source citations.")


def resolve_citations(result, source_map):

    validate_source_answer(result, source_map)

    resolved_sections = []

    for section in result["sections"]:

        citations = []

        for source_id in section["source_ids"]:

            source = source_map[source_id]

            citations.append({
                "source_id": source_id,
                "chunk_id": source["id"],
                "document_id": source["document_id"],
                "document_name": source["document_name"],
                "page": source["page"],
                "text": source["text"]
            })

        resolved_sections.append({
            "text": section["text"],
            "citations": citations
        })

    return {
        "status": result["status"],
        "sections": resolved_sections
    }
