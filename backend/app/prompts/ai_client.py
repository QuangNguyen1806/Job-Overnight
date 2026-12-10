
import json
import logging
import os
import random
import time

from dotenv import load_dotenv
from pydantic import ValidationError

from openai import (
    OpenAI,
    APIStatusError,
    APIConnectionError,
    NotFoundError,
)

load_dotenv()

logger = logging.getLogger("app.ai_client")

_CLIENT: OpenAI | None = None
_CLIENT_TIMEOUT_SECONDS = 30.0
_GENERATE_JSON_MAX_ATTEMPTS = 2


def get_ai_client() -> OpenAI:
    global _CLIENT

    api_key = os.getenv("OPENROUTER_API_KEY")

    if not api_key:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not configured."
        )

    if _CLIENT is None:
        _CLIENT = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
            max_retries=0,
            timeout=_CLIENT_TIMEOUT_SECONDS,
        )

    return _CLIENT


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
    model = get_model()
    client = get_ai_client()

    json_schema = prepare_schema(schema)

    strict = True

    for attempt in range(_GENERATE_JSON_MAX_ATTEMPTS):
        started = time.perf_counter()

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
                        "schema": json_schema,
                    },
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
                        "content": instructions,
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                temperature=0.0,
                response_format=response_format,
                extra_body={
                    "provider": {
                        "require_parameters": strict,
                        "data_collection": "allow",
                    }
                },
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

            elapsed_ms = (time.perf_counter() - started) * 1000
            logger.info(
                "LLM model=%s attempt=%s duration_ms=%.1f",
                response.model,
                attempt + 1,
                elapsed_ms,
            )

            return result

        except NotFoundError as e:
            if not strict or "requested parameters" not in str(e):
                raise

            logger.warning(
                "No provider supports strict JSON schema; retrying plain JSON."
            )

            strict = False

        except APIStatusError as e:
            if e.status_code not in (
                408,
                429,
                500,
                502,
                503,
                504,
            ):
                raise

            if attempt == _GENERATE_JSON_MAX_ATTEMPTS - 1:
                raise

            wait_time = (2**attempt) + random.uniform(0, 1)

            logger.warning(
                "OpenRouter API error %s; retry in %.2fs",
                e.status_code,
                wait_time,
            )

            time.sleep(wait_time)

        except (
            APIConnectionError,
            ValidationError,
            ValueError,
        ) as e:
            if attempt == _GENERATE_JSON_MAX_ATTEMPTS - 1:
                raise

            wait_time = (2**attempt) + random.uniform(0, 1)

            logger.warning(
                "LLM failure %s; retry in %.2fs",
                type(e).__name__,
                wait_time,
            )

            time.sleep(wait_time)