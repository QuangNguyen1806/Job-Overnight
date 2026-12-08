
import os
import json
import time
import random

from dotenv import load_dotenv
from pydantic import ValidationError

from openai import (
    OpenAI,
    APIStatusError,
    APIConnectionError,
    NotFoundError
)

load_dotenv()


def get_ai_client():

    api_key = os.getenv("OPENROUTER_API_KEY")

    if not api_key:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not configured."
        )

    return OpenAI(
        api_key=api_key,
        base_url="https://openrouter.ai/api/v1",
        max_retries=0,
        timeout=120.0
    )


def get_model():

    model = os.getenv("OPENROUTER_MODEL")

    if not model:
        raise RuntimeError(
            "OPENROUTER_MODEL is not configured."
        )

    return model


def prepare_schema(schema):

    json_schema = schema.model_json_schema()

    def normalize(node):

        if isinstance(node, dict):

            if node.get("type") == "object":

                node["additionalProperties"] = False

                if "properties" in node:
                    node["required"] = list(
                        node["properties"].keys()
                    )

            node.pop("default", None)

            for value in node.values():
                normalize(value)

        elif isinstance(node, list):

            for item in node:
                normalize(item)

    normalize(json_schema)

    return json_schema


def generate_json(prompt, schema):

    # Initialize only when an AI request is made.
    model = get_model()
    client = get_ai_client()

    max_retries = 3

    json_schema = prepare_schema(schema)

    # Strict schema output first. If no provider that keeps data private supports it
    # (common for free models), ask for plain JSON with the schema in the prompt;
    # model_validate_json below still rejects anything that does not match.
    strict = True

    for attempt in range(max_retries):

        try:

            if strict:
                instructions = (
                    "Return valid JSON matching the "
                    "provided schema. Do not include "
                    "markdown or additional commentary."
                )
                response_format = {
                    "type": "json_schema",
                    "json_schema": {
                        "name": schema.__name__,
                        "strict": True,
                        "schema": json_schema
                    }
                }
            else:
                instructions = (
                    "Return only valid JSON matching this "
                    "JSON schema. Do not include markdown "
                    "or additional commentary.\n"
                    + json.dumps(json_schema)
                )
                response_format = {"type": "json_object"}

            response = client.chat.completions.create(

                model=model,

                messages=[
                    {
                        "role": "system",
                        "content": instructions
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],

                temperature=0.0,

                response_format=response_format,

                extra_body={
                    "provider": {
                        "require_parameters": strict,
                        "data_collection": "allow"
                    }
                }
            )

            if not response.choices:
                raise ValueError(
                    "OpenRouter returned no choices."
                )

            choice = response.choices[0]

            if choice.finish_reason == "length":
                raise ValueError(
                    "AI response was truncated."
                )

            content = choice.message.content

            if not content:
                raise ValueError(
                    "OpenRouter returned an empty response."
                )

            result = schema.model_validate_json(content)

            print(f"Model used: {response.model}")

            return result

        except NotFoundError as e:

            # "No endpoints found that can handle the requested parameters":
            # retry once without strict schema output.
            if not strict or "requested parameters" not in str(e):
                raise

            print("No provider supports strict JSON schema output. Retrying with plain JSON...")

            strict = False

        except APIStatusError as e:

            if e.status_code not in (
                408, 429, 500, 502, 503, 504
            ):
                raise

            if attempt == max_retries - 1:
                raise

            wait_time = (
                (2 ** attempt) + random.uniform(0, 1)
            )

            print(
                f"OpenRouter API error {e.status_code}. "
                f"Retrying in {wait_time:.2f} seconds..."
            )

            time.sleep(wait_time)

        except (
            APIConnectionError,
            ValidationError,
            ValueError
        ) as e:

            if attempt == max_retries - 1:
                raise

            wait_time = (
                (2 ** attempt) + random.uniform(0, 1)
            )

            print(
                f"Connection or response validation failed "
                f"({type(e).__name__}). "
                f"Retrying in {wait_time:.2f} seconds..."
            )

            time.sleep(wait_time)
