
import json

from statistics import mean
from time import sleep

from backend.config import BASE_DIR
from evaluation.faithfulness import evaluate_faithfulness
from evaluation.answer_relevance import evaluate_relevance


INPUT_FILE = BASE_DIR / "final_evaluation_results.json"

OUTPUT_FILE = BASE_DIR / "final_quality_results.json"

REQUEST_DELAY = 10


def load_json(path):

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def save_results(results):

    temporary = OUTPUT_FILE.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            results,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    temporary.replace(OUTPUT_FILE)


def print_question_result(item):

    print("\n" + "=" * 65)

    print(item["id"], "-", item["question"])

    faithfulness = item.get("faithfulness")

    relevance = item.get("relevance")

    if faithfulness is not None:

        print(
            f"Faithfulness: "
            f"{faithfulness['score']:.2%}"
        )

        print(
            "Supported claims:",
            faithfulness["supported_claims"],
            "/",
            faithfulness["total_claims"]
        )

        for claim in faithfulness["claims"]:

            if not claim["supported"]:

                print("\nUNSUPPORTED CLAIM")
                print("Claim:", claim["claim"])
                print("Reason:", claim["reason"])

    if relevance is not None:

        print(
            f"\nAnswer relevance: "
            f"{relevance['score']:.2%}"
        )

        for criterion, evaluation in (
            relevance["criteria"].items()
        ):

            print(
                f"{criterion}: "
                f"{evaluation['score']}/4"
            )


def print_summary(results):

    faithful = [
        item["faithfulness"]
        for item in results
        if item.get("faithfulness") is not None
    ]

    relevant = [
        item["relevance"]
        for item in results
        if item.get("relevance") is not None
    ]

    print("\n" + "=" * 65)

    print("STUDYRAG ANSWER QUALITY EVALUATION")

    print("=" * 65)

    print("Total answers:", len(results))

    print(
        "Completed faithfulness evaluations:",
        len(faithful)
    )

    print(
        "Completed relevance evaluations:",
        len(relevant)
    )

    if faithful:

        total_claims = sum(
            item["total_claims"]
            for item in faithful
        )

        supported_claims = sum(
            item["supported_claims"]
            for item in faithful
        )

        macro = mean(
            item["score"]
            for item in faithful
        )

        micro = (
            supported_claims / total_claims
            if total_claims else 0
        )

        print("\nFAITHFULNESS")

        print(f"Macro faithfulness: {macro:.2%}")

        print(f"Micro faithfulness: {micro:.2%}")

        print("Total factual claims:", total_claims)

        print("Supported claims:", supported_claims)

        print(
            "Unsupported claims:",
            total_claims - supported_claims
        )

        fully_faithful = sum(
            item["score"] == 1.0
            for item in faithful
        )

        print(
            "Fully faithful answers:",
            f"{fully_faithful}/{len(faithful)}"
        )

    if relevant:

        print("\nANSWER RELEVANCE")

        overall = mean(
            item["score"]
            for item in relevant
        )

        print(f"Overall relevance: {overall:.2%}")

        for criterion in [
            "directness",
            "completeness",
            "focus"
        ]:

            score = mean(
                item["criteria"][criterion]["score"]
                for item in relevant
            )

            print(
                f"{criterion.capitalize()}: "
                f"{score:.2f}/4"
            )

    print("\nResults saved to:", OUTPUT_FILE)


def main():

    benchmark = load_json(INPUT_FILE)

    answered = [
        item
        for item in benchmark
        if item["request_success"]
        and item["status"] == "answered"
    ]

    previous_results = (
        load_json(OUTPUT_FILE)
        if OUTPUT_FILE.exists()
        else []
    )

    previous_by_id = {
        item["id"]: item
        for item in previous_results
    }

    results = []

    for source in answered:

        answer = "\n\n".join(
            section["text"]
            for section in source["result"]["sections"]
        )

        item = previous_by_id.get(source["id"])

        if (
            item is None
            or item.get("answer") != answer
            or item.get("context_chunks")
            != source["context_chunks"]
            or item.get("question") != source["question"]
        ):

            item = {
                "id": source["id"],
                "question": source["question"],
                "answer": answer,
                "context_chunks": source["context_chunks"],
                "faithfulness": None,
                "relevance": None,
                "errors": {}
            }

        results.append(item)

    save_results(results)

    for index, item in enumerate(results, start=1):

        print(
            f"\n[{index}/{len(results)}] "
            f"{item['question']}"
        )

        if item["faithfulness"] is None:

            print("Evaluating faithfulness...")

            try:

                item["faithfulness"] = (
                    evaluate_faithfulness(
                        item["answer"],
                        item["context_chunks"]
                    )
                )

                item["errors"].pop(
                    "faithfulness", None
                )

            except Exception as error:

                item["errors"]["faithfulness"] = str(
                    error
                )

                print("Faithfulness error:", error)

            save_results(results)

            sleep(REQUEST_DELAY)

        else:

            print("Faithfulness already evaluated.")

        if item["relevance"] is None:

            print("Evaluating answer relevance...")

            try:

                item["relevance"] = evaluate_relevance(
                    item["question"],
                    item["answer"]
                )

                item["errors"].pop(
                    "relevance", None
                )

            except Exception as error:

                item["errors"]["relevance"] = str(
                    error
                )

                print("Relevance error:", error)

            save_results(results)

            sleep(REQUEST_DELAY)

        else:

            print("Relevance already evaluated.")

        print_question_result(item)

    print_summary(results)


if __name__ == "__main__":
    main()
