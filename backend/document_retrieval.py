
from backend.document_ingestion import get_collection
from backend.ai_provider import get_embedding


class DocumentRetriever:

    def __init__(self):

        self.collection = get_collection()

    def list_documents(self):

        data = self.collection.get(
            include=["metadatas"]
        )

        documents = {}

        for metadata in data["metadatas"]:

            document_id = metadata["document_id"]

            if document_id not in documents:

                documents[document_id] = {
                    "document_id": document_id,
                    "document_name": metadata["document_name"],
                    "chunk_count": 0,
                    "pages": set()
                }

            documents[document_id]["chunk_count"] += 1

            documents[document_id]["pages"].add(
                metadata["page"]
            )

        results = []

        for document in documents.values():

            results.append({
                "document_id": document["document_id"],
                "document_name": document["document_name"],
                "chunk_count": document["chunk_count"],
                "readable_pages": len(document["pages"])
            })

        return results

    def search(
        self,
        question,
        top_k=10,
        document_id=None
    ):

        question = question.strip()

        if not question:
            raise ValueError("Question cannot be empty.")

        if type(top_k) is not int or top_k <= 0:
            raise ValueError("Invalid top_k.")

        total_chunks = self.collection.count()

        if total_chunks == 0:
            return []

        query_options = {}

        if document_id is not None:

            existing = self.collection.get(
                where={"document_id": document_id},
                include=[]
            )

            available_chunks = len(existing["ids"])

            if available_chunks == 0:
                return []

            query_options["where"] = {
                "document_id": document_id
            }

        else:

            available_chunks = total_chunks

        embedding = get_embedding(question)

        results = self.collection.query(
            query_embeddings=[embedding],
            n_results=min(top_k, available_chunks),
            include=[
                "documents",
                "metadatas",
                "distances"
            ],
            **query_options
        )

        candidates = []

        for index, chunk_id in enumerate(
            results["ids"][0]
        ):

            metadata = results["metadatas"][0][index]

            candidates.append({
                "id": chunk_id,
                "text": results["documents"][0][index],
                "document_id": metadata["document_id"],
                "document_name": metadata["document_name"],
                "page": metadata["page"],
                "chunk_index": metadata["chunk_index"],
                "distance": float(
                    results["distances"][0][index]
                )
            })

        return candidates


if __name__ == "__main__":

    retriever = DocumentRetriever()

    documents = retriever.list_documents()

    print("\nAVAILABLE DOCUMENTS")
    print("=" * 60)

    if not documents:

        print("No documents indexed.")

    else:

        print("0. Search all documents")

        for index, document in enumerate(
            documents, start=1
        ):

            print(
                f"{index}. {document['document_name']} "
                f"({document['chunk_count']} chunks)"
            )

        choice = input("\nSelect document: ").strip()

        if (
            not choice.isdigit()
            or int(choice) > len(documents)
        ):

            print("Invalid selection.")

        else:

            choice = int(choice)

            document_id = None

            if choice != 0:

                document_id = documents[
                    choice - 1
                ]["document_id"]

            question = input(
                "\nAsk your documents: "
            )

            results = retriever.search(
                question,
                document_id=document_id
            )

            print("\nRETRIEVAL RESULTS")
            print("=" * 60)

            for rank, result in enumerate(
                results, start=1
            ):

                print(f"\nRank {rank}")
                print("Document:", result["document_name"])
                print("Page:", result["page"])
                print(f"Distance: {result['distance']:.4f}")
                print("Text:", result["text"][:300])
