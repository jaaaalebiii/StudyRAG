
import json

from time import sleep

from evaluation.evaluate_final import (
    DATASET_FILE,
    RESULTS_FILE,
    evaluate_question,
    save_results,
    print_summary
)

from backend.document_chat_engine import DocumentChatEngine


def main():

    dataset = json.loads(
        DATASET_FILE.read_text(encoding="utf-8")
    )

    results = json.loads(
        RESULTS_FILE.read_text(encoding="utf-8")
    )

    questions = {
        item["id"]: item
        for item in dataset
    }

    failed_indices = [
        index
        for index, result in enumerate(results)
        if not result["request_success"]
    ]

    print("Failed questions:", len(failed_indices))

    engine = DocumentChatEngine(max_turns=5)

    for index in failed_indices:

        previous = results[index]

        item = questions[previous["id"]]

        print("\nRetrying:", item["question"])

        sleep(60)

        result = evaluate_question(
            item,
            engine
        )

        if result["request_success"]:

            results[index] = result

            save_results(results)

            print("Recovery successful.")

        else:

            print("Retry failed:", result["error"])

    print_summary(results)


if __name__ == "__main__":
    main()
