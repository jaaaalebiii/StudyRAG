
import json
import logging

from time import sleep

from google.genai import types


logger = logging.getLogger(__name__)


class LLMValidationError(ValueError):

    pass


def generate_validated_json(
    client,
    model,
    prompt,
    schema,
    validator,
    stage="generation",
    max_attempts=2
):

    if type(max_attempts) is not int or max_attempts < 1:
        raise ValueError("Invalid attempt limit.")

    current_prompt = prompt

    last_error = None

    for attempt in range(1, max_attempts + 1):

        response = client.models.generate_content(
            model=model,
            contents=current_prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=schema,
                temperature=0
            )
        )

        try:

            if not response.text:
                raise ValueError("Empty model response.")

            result = json.loads(response.text)

# Validate the response structure locally
            schema.model_validate(result, strict=True)

# Validate application-specific requirements
            validator(result)

            return result
        except ValueError as error:

            last_error = error

            logger.warning(
                "%s validation failed. Attempt %s/%s.",
                stage,
                attempt,
                max_attempts
            )

            if attempt == max_attempts:
                break

            current_prompt = (
                prompt
                + "\n\nRESPONSE CORRECTION:\n"
                + "The previous response failed validation.\n"
                + f"Validation issue: {error}\n"
                + "Return a corrected response satisfying "
                + "all original requirements."
            )

            sleep(2)

    raise LLMValidationError(
        f"{stage} failed validation after "
        f"{max_attempts} attempts."
    ) from last_error
