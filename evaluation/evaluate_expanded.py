
import json

from statistics import mean, median
from time import perf_counter, sleep
from math import ceil

from backend.config import BASE_DIR
from backend.document_chat_engine import DocumentChatEngine

from evaluation.evaluate_final import (
    source_pairs,
    calculate_retrieval_metrics,
    check_citation_validity
)


DATASET_FILE = BASE_DIR / "expanded_evaluation_dataset.json"

RESULTS_FILE = BASE_DIR / "expanded_evaluation_results.json"

QUESTION_DELAY = 25


def load_json(path):

    return json.loads(
        path.read_text(encoding="utf-8")
    )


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


def get_cited_documents(result):

    return {
        citation["document_id"]
        for section in result.get("sections", [])
        for citation in section.get("citations", [])
    }


def evaluate_question(item, engine):

    start = perf_counter()
    stage = "setup"

    history_results = []

    try:

        engine.clear_history()

        engine.select_document(
            item["document_scope"]
        )

        # Recreate the conversation using real answers.

        for history_question in item["history"]:

            stage = "history"

            history_result = engine.ask(
                history_question
            )

            history_results.append(history_result)

            if history_result["status"] != "answered":

                raise RuntimeError(
                    "Conversation setup question "
                    "was not answered."
                )

            sleep(QUESTION_DELAY)

        # Measure only the target question.

        stage = "target"

        start = perf_counter()

        result = engine.ask(
            item["question"]
        )

        latency = perf_counter() - start

        stage = "evaluation"

        trace = engine.last_trace

        candidates = trace.get(
            "candidates", []
        )

        ranked = trace.get(
            "ranked_chunks", []
        )

        context = trace.get(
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

        answerability_correct = (
            actual_answerable == item["answerable"]
        )

        cited_documents = get_cited_documents(
            result
        )

        expected_documents = set(
            item["expected_documents"]
        )

        # Cross-document citation coverage.

        document_coverage = None

        if expected_documents:

            document_coverage = (
                len(
                    cited_documents
                    & expected_documents
                )
                / len(expected_documents)
            )

        # Check whether retrieval and citations
        # respect the selected document.

        scope_valid = None

        scope = item["document_scope"]

        if scope is not None:

            retrieved_documents = {
                chunk["document_id"]
                for chunk in candidates + ranked + context
            }

            scope_valid = (
                retrieved_documents
                | cited_documents
            ).issubset({scope})

        return {
            "id": item["id"],
            "category": item["category"],
            "question": item["question"],

            "expected_answerable": item["answerable"],

            "status": result["status"],

            "request_success": True,

            "answerability_correct":
                answerability_correct,

            "latency_seconds":
                round(latency, 3),

            "before_reranking":
                calculate_retrieval_metrics(
                    source_pairs(candidates[:5]),
                    relevant
                ),

            "after_reranking":
                calculate_retrieval_metrics(
                    source_pairs(context),
                    relevant
                ),

            "citation_valid":
                check_citation_validity(
                    result,
                    context
                ),

            "expected_documents":
                sorted(expected_documents),

            "cited_documents":
                sorted(cited_documents),

            "document_coverage":
                document_coverage,

            "scope_valid":
                scope_valid,

            "expected_concepts":
                item["expected_concepts"],

            "history_results":
                history_results,

            "standalone_query":
                result["standalone_query"],

            "context_chunks":
                context,

            "candidate_sources":
                source_pairs(candidates),

            "context_sources":
                source_pairs(context),

            "result": result
        }

    except Exception as error:

        return {
            "id": item["id"],
            "category": item["category"],
            "question": item["question"],

            "expected_answerable":
                item["answerable"],

            "status": "error",

            "request_success": False,

            "answerability_correct": False,

            "failed_stage": stage,

            "history_results":
                history_results,

            "error": str(error)
        }


def print_summary(results, dataset):

    total = len(dataset)

    if not results:
        return

    successful = [
        item for item in results
        if item["request_success"]
    ]

    answered = [
        item for item in successful
        if item["status"] == "answered"
    ]

    retrieval = [
        item for item in successful
        if item["before_reranking"] is not None
    ]

    cross_document = [
        item for item in successful
        if item["category"] == "cross_document"
    ]

    scoped = [
        item for item in successful
        if item["scope_valid"] is not None
    ]

    conversational = [
        item for item in successful
        if item["category"] == "conversational"
    ]

    print("\n" + "=" * 65)
    print("STUDYRAG EXPANDED EVALUATION")
    print("=" * 65)

    print("Planned questions:", total)

    print("Attempted questions:", len(results))

    print("Successful requests:", len(successful))

    print("Generated answers:", len(answered))

    print(
        "Completed request success rate:",
        f"{len(successful) / len(results):.2%}"
    )

    print(
        "Answerability accuracy:",
        f"{mean(r['answerability_correct'] for r in results):.2%}"
    )

    first_pass_success = sum(
        item["attempt_history"][0]["request_success"]
        for item in results
    )

    print(
        "First-pass request success:",
        f"{first_pass_success / len(results):.2%}"
    )

    print("\nCATEGORY PERFORMANCE")

    categories = sorted({
        item["category"]
        for item in dataset
    })

    for category in categories:

        group = [
            item for item in results
            if item["category"] == category
        ]

        correct = sum(
            item["answerability_correct"]
            for item in group
        )

        planned = sum(
            item["category"] == category
            for item in dataset
        )

        print(
            f"{category}: "
            f"{correct}/{planned} correct decisions"
        )

    print("\nRETRIEVAL PERFORMANCE")

    print(
        "Evaluated questions:",
        len(retrieval)
    )

    if retrieval:

        for metric in [
            "recall_at_5",
            "precision_at_5",
            "reciprocal_rank_at_5"
        ]:

            before = mean(
                item["before_reranking"][metric]
                for item in retrieval
            )

            after = mean(
                item["after_reranking"][metric]
                for item in retrieval
            )

            print(
                f"{metric}: "
                f"{before:.4f} -> {after:.4f}"
            )

    print("\nCITATION PERFORMANCE")

    if answered:

        print(
            "Citation validity:",
            f"{mean(r['citation_valid'] for r in answered):.2%}"
        )

    print("\nCROSS-DOCUMENT PERFORMANCE")

    if cross_document:

        coverage = mean(
            item["document_coverage"]
            for item in cross_document
        )

        fully_covered = sum(
            item["document_coverage"] == 1.0
            for item in cross_document
        )

        print(
            "Mean document coverage:",
            f"{coverage:.2%}"
        )

        print(
            "All required documents cited:",
            f"{fully_covered}/{len(cross_document)}"
        )

    print("\nSCOPE ISOLATION")

    if scoped:

        valid = sum(
            item["scope_valid"]
            for item in scoped
        )

        print(
            "Scope respected:",
            f"{valid}/{len(scoped)}"
        )

        print(
            "Scope violations:",
            len(scoped) - valid
        )

    print("\nCONVERSATIONAL PERFORMANCE")

    for item in conversational:

        print("\nQuestion:", item["question"])

        print(
            "Rewritten:",
            item["standalone_query"]
        )

        print("Status:", item["status"])

        print(
            "Expected concepts:",
            ", ".join(item["expected_concepts"])
        )

    print(
        "\nSemantic correctness of conversational "
        "rewrites and answers requires review."
    )

    latencies = sorted(
        item["latency_seconds"]
        for item in successful
    )

    if latencies:

        p95_index = ceil(
            0.95 * len(latencies)
        ) - 1

        print("\nTARGET QUESTION LATENCY")

        print(
            f"Mean: {mean(latencies):.2f}s"
        )

        print(
            f"Median: {median(latencies):.2f}s"
        )

        print(
            f"P95: {latencies[p95_index]:.2f}s"
        )

    errors = [
        item for item in results
        if not item["request_success"]
    ]

    print("\nUnresolved errors:", len(errors))

    for item in errors:

        print(
            item["id"],
            item.get("failed_stage"),
            item["error"]
        )

    print("\nResults saved to:", RESULTS_FILE)


def main():

    dataset = load_json(DATASET_FILE)

    engine = DocumentChatEngine(
        max_turns=5
    )

    documents = engine.list_documents()

    available_ids = {
        document["document_id"]
        for document in documents
    }

    required_ids = set()

    for item in dataset:

        if item["document_scope"] is not None:

            required_ids.add(
                item["document_scope"]
            )

        required_ids.update(
            item["expected_documents"]
        )

        required_ids.update(
            source["document_id"]
            for source in item["relevant_sources"]
        )

    if available_ids != required_ids:

        raise RuntimeError(
            "Indexed documents do not match "
            "the benchmark corpus."
        )

    if sum(
        document["chunk_count"]
        for document in documents
    ) != 126:

        raise RuntimeError(
            "Benchmark chunk count has changed."
        )

    previous_results = (
        load_json(RESULTS_FILE)
        if RESULTS_FILE.exists()
        else []
    )

    results_by_id = {
        item["id"]: item
        for item in previous_results
    }

    for index, item in enumerate(dataset, start=1):

        previous = results_by_id.get(
            item["id"]
        )

        if previous is not None:

            if previous.get("benchmark_item") != item:

                raise RuntimeError(
                    "Benchmark dataset has changed. "
                    "Archive the old results first."
                )

            if previous["request_success"]:

                print(
                    "Skipping completed:",
                    item["id"]
                )

                continue

        print(
            f"\n[{index}/{len(dataset)}] "
            f"{item['id']} - {item['question']}"
        )

        result = evaluate_question(
            item,
            engine
        )

        attempts = (
            previous.get("attempt_history", [])
            if previous
            else []
        )

        attempts.append({
            "request_success":
                result["request_success"],

            "status":
                result["status"],

            "error":
                result.get("error")
        })

        result["attempt_history"] = attempts

        result["benchmark_item"] = item

        results_by_id[item["id"]] = result

        results = [
            results_by_id[question["id"]]
            for question in dataset
            if question["id"] in results_by_id
        ]

        save_results(results)

        print("Status:", result["status"])

        print(
            "Answerability correct:",
            result["answerability_correct"]
        )

        if result["request_success"]:

            print(
                "Latency:",
                result["latency_seconds"],
                "seconds"
            )

            if item["history"]:

                print(
                    "Rewritten query:",
                    result["standalone_query"]
                )

            sleep(QUESTION_DELAY)

        else:

            print("Error:", result["error"])

            if (
                "429" in result["error"]
                or "RESOURCE_EXHAUSTED"
                in result["error"]
            ):

                print(
                    "Quota exceeded. "
                    "Progress saved. Resume after "
                    "the quota becomes available."
                )

                break

            sleep(QUESTION_DELAY)

    results = [
        results_by_id[item["id"]]
        for item in dataset
        if item["id"] in results_by_id
    ]

    print_summary(results, dataset)


if __name__ == "__main__":
    main()
