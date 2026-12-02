
def unique_pages(pages):

    seen = set()
    result = []

    for page in pages:

        if page not in seen:
            result.append(page)
            seen.add(page)

    return result


def recall_at_k(retrieved_pages, relevant_pages, k):

    if k <= 0:
        raise ValueError("K must be positive.")

    retrieved = unique_pages(retrieved_pages)[:k]

    relevant = set(relevant_pages)

    if not relevant:
        return None

    hits = set(retrieved) & relevant

    return len(hits) / len(relevant)



def precision_at_k(retrieved_pages, relevant_pages, k):

    if k <= 0:
        raise ValueError("K must be positive.")

    retrieved = unique_pages(retrieved_pages)[:k]

    relevant = set(relevant_pages)

    hits = set(retrieved) & relevant

    return len(hits) / k



def reciprocal_rank(retrieved_pages, relevant_pages, k):

    if k <= 0:
        raise ValueError("K must be positive.")

    retrieved = unique_pages(retrieved_pages)[:k]

    relevant = set(relevant_pages)

    for rank, page in enumerate(retrieved, start=1):

        if page in relevant:
            return 1 / rank

    return 0.0



if __name__ == "__main__":

    retrieved_pages = [35, 21, 26, 30, 36, 32, 31]

    relevant_pages = [26, 30, 31, 32]

    k = 5

    recall = recall_at_k(
        retrieved_pages, relevant_pages, k
    )

    precision = precision_at_k(
        retrieved_pages, relevant_pages, k
    )

    rr = reciprocal_rank(
        retrieved_pages, relevant_pages, k
    )

    print(f"Recall@{k}: {recall:.4f}")
    print(f"Precision@{k}: {precision:.4f}")
    print(f"Reciprocal Rank@{k}: {rr:.4f}")

