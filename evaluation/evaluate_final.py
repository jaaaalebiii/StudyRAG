
import json

from statistics import mean, median
from time import perf_counter, sleep
from math import ceil

from backend.config import BASE_DIR
from backend.document_chat_engine import DocumentChatEngine

from evaluation.evaluation_metrics import (
    recall_at_k,
    precision_at_k,
    reciprocal_rank
)


DATASET_FILE = BASE_DIR / "final_evaluation_dataset.json"

RESULTS_FILE = BASE_DIR / "final_evaluation_results.json"

K = 5

QUESTION_DELAY = 20


def source_pairs(chunks):

    return [
        (
            chunk["document_id"],
            int(chunk["page"])
        )
        for chunk in chunks
    ]


def calculate_retrieval_metrics(
    retrieved,
    relevant
):

    if not relevant:
        return None

    return {
        "recall_at_5": recall_at_k(
            retrieved, relevant, K
        ),

        "precision_at_5": precision_at_k(
            retrieved, relevant, K
        ),

        "reciprocal_rank_at_5": reciprocal_rank(
            retrieved, relevant, K
        )
    }


def check_citation_validity(
    result,
    context_chunks
):

    if result["status"] != "answered":
        return None

    allowed = {
        (
            chunk["document_id"],
            int(chunk["page"]),
            chunk["text"]
        )
        for chunk in context_chunks
    }

    sections = result["sections"]

    if not sections:
        return False

    for section in sections:

        citations = section.get("citations", [])

        if not citations:
            return False

        for citation in citations:

            identity = (
                citation["document_id"],
                int(citation["page"]),
                citation["text"]
            )

            if identity not in allowed:
                return False

    return True


def evaluate_question(item, engine):

    engine.clear_history()

    engine.select_document(
        item["document_scope"]
    )

    start = perf_counter()

    try:

        result = engine.ask(
            item["question"]
        )

        latency = perf_counter() - start

        trace = engine.last_trace

        candidates = trace.get(
            "candidates", []
        )

        ranked_chunks = trace.get(
            "ranked_chunks", []
        )

        context_chunks = trace.get(
            "context_chunks", []
        )

        relevant = [
            (
                source["document_id"],
                source["page"]
            )
            for source in item["relevant_sources"]
        ]

        actual_answerable = (
            result["status"] == "answered"
        )

        return {
            "id": item["id"],

            "question": item["question"],

            "expected_answerable": item["answerable"],

            "status": result["status"],

            "request_success": True,

            "answerability_correct": (
                actual_answerable == item["answerable"]
            ),

            "latency_seconds": round(latency, 3),

            "before_reranking":
                calculate_retrieval_metrics(
                    source_pairs(candidates[:5]),
                    relevant
                ),

            "after_reranking":
                calculate_retrieval_metrics(
                    source_pairs(context_chunks),
                    relevant
                ),

            "citation_valid":
                check_citation_validity(
                    result,
                    context_chunks
                ),

            "candidate_sources":
                source_pairs(candidates),

            "ranked_sources":
                source_pairs(ranked_chunks),

            "context_sources":
                source_pairs(context_chunks),

            "context_chunks": context_chunks,

            "result": result
        }

    except Exception as error:

        return {
            "id": item["id"],

            "question": item["question"],

            "expected_answerable": item["answerable"],

            "status": "error",

            "request_success": False,

            "answerability_correct": False,

            "latency_seconds": round(
                perf_counter() - start, 3
            ),

            "error": str(error)
        }


def save_results(results):

    temporary = RESULTS_FILE.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            results,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    temporary.replace(RESULTS_FILE)


def print_summary(results):

    if not results:
        return

    successful = [
        result
        for result in results
        if result["request_success"]
    ]

    retrieval_results = [
        result
        for result in successful
        if result["before_reranking"] is not None
    ]

    answered = [
        result
        for result in successful
        if result["status"] == "answered"
    ]

    latencies = sorted(
        result["latency_seconds"]
        for result in successful
    )

    print("\n" + "=" * 65)
    print("STUDYRAG FINAL EVALUATION")
    print("=" * 65)

    print("Total questions:", len(results))
    print("Successful requests:", len(successful))
    print("Generated answers:", len(answered))

    print(
        "Request success rate:",
        f"{len(successful) / len(results):.2%}"
    )

    print(
        "Answerability accuracy:",
        f"{mean(r['answerability_correct'] for r in results):.2%}"
    )

    print("\nRETRIEVAL PERFORMANCE")
    print("Evaluated questions:", len(retrieval_results))

    if retrieval_results:

        for metric in [
            "recall_at_5",
            "precision_at_5",
            "reciprocal_rank_at_5"
        ]:

            before = mean(
                result["before_reranking"][metric]
                for result in retrieval_results
            )

            after = mean(
                result["after_reranking"][metric]
                for result in retrieval_results
            )

            print(
                f"{metric}: "
                f"{before:.4f} -> {after:.4f}"
            )

    if answered:

        citation_rate = mean(
            result["citation_valid"]
            for result in answered
        )

        print(
            "\nCitation validity:",
            f"{citation_rate:.2%}"
        )

    if latencies:

        p95_index = ceil(
            0.95 * len(latencies)
        ) - 1

        print("\nLATENCY")

        print(
            f"Mean: {mean(latencies):.2f}s"
        )

        print(
            f"Median: {median(latencies):.2f}s"
        )

        print(
            f"P95: {latencies[p95_index]:.2f}s"
        )

    print("\nResults saved to:", RESULTS_FILE)


def main():

    dataset = json.loads(
        DATASET_FILE.read_text(
            encoding="utf-8"
        )
    )

    engine = DocumentChatEngine(max_turns=5)

    available_ids = {
        document["document_id"]
        for document in engine.list_documents()
    }

    required_ids = {
        item["document_scope"]
        for item in dataset
        if item["document_scope"] is not None
    }

    if not required_ids.issubset(available_ids):

        raise RuntimeError(
            "Required benchmark documents are missing."
        )

    if RESULTS_FILE.exists():

        raise RuntimeError(
            "Results already exist. Rename the existing "
            "results file before starting another run."
        )

    results = []

    for index, item in enumerate(dataset, start=1):

        print(
            f"\n[{index}/{len(dataset)}] "
            f"{item['question']}"
        )

        result = evaluate_question(
            item,
            engine
        )

        results.append(result)

        save_results(results)

        print("Status:", result["status"])

        print(
            "Answerability correct:",
            result["answerability_correct"]
        )

        print(
            "Latency:",
            result["latency_seconds"],
            "seconds"
        )

        if result["status"] == "error":
            print("Error:", result["error"])

        if index < len(dataset):
            sleep(QUESTION_DELAY)

    print_summary(results)


if __name__ == "__main__":
    main()
