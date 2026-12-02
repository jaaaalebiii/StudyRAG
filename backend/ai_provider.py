
from google import genai
from google.genai import types

from backend.config import EMBEDDING_MODEL


gemini = genai.Client(
    http_options=types.HttpOptions(
        retry_options=types.HttpRetryOptions(
            attempts=3,
            initial_delay=1.0,
            exp_base=2.0,
            max_delay=10.0,
            jitter=1.0,
            http_status_codes=[
                408, 429, 500, 502, 503, 504
            ]
        )
    )
)


def get_embedding(text):

    response = gemini.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=text
    )

    return response.embeddings[0].values
