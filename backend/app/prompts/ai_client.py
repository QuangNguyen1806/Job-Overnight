# # from google import genai
# # from google.genai import types
# # from dotenv import load_dotenv
# # import os, json

# # load_dotenv()


# # client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))


# # def generate_json(prompt, schema):
# #     response = client.models.generate_content(
# #         model="gemini-3.5-flash",
# #         contents=prompt,
# #         config=types.GenerateContentConfig(
# #             response_mime_type="application/json",
# #             response_schema=schema,
# #         )
# #     )

# #     return response.parsed

# from google import genai
# from google.genai import types
# from dotenv import load_dotenv
# import os
# import time

# load_dotenv()

# client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))


# def generate_json(prompt, schema):
#     max_retries = 3

#     for attempt in range(max_retries):
#         try:
#             response = client.models.generate_content(
#                 model="gemini-3.5-flash",
#                 contents=prompt,
#                 config=types.GenerateContentConfig(
#                     response_mime_type="application/json",
#                     response_schema=schema,
#                 )
#             )

#             return response.parsed

#         except Exception as e:
#             error_message = str(e)

#             # Retry temporary API errors
#             if "503" in error_message or "429" in error_message:

#                 if attempt == max_retries - 1:
#                     raise

#                 wait_time = 2 ** attempt

#                 print(
#                     f"Gemini temporarily unavailable. "
#                     f"Retrying in {wait_time} seconds..."
#                 )

#                 time.sleep(wait_time)

#             else:
#                 # Don't retry other errors
#                 raise


import os
import time
import random

from dotenv import load_dotenv
from pydantic import ValidationError

from openai import (
    OpenAI,
    APIStatusError,
    APIConnectionError
)

load_dotenv()

API_KEY = os.getenv("OPENROUTER_API_KEY")

MODEL = os.getenv(
    "OPENROUTER_MODEL",
    "openrouter/free"
)

if not API_KEY:
    raise ValueError("OPENROUTER_API_KEY is missing.")

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=API_KEY,
    max_retries=0,
    timeout=120.0
)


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

    max_retries = 3

    json_schema = prepare_schema(schema)

    for attempt in range(max_retries):

        try:

            response = client.chat.completions.create(

                model=MODEL,

                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Return valid JSON matching the "
                            "provided schema. Do not include "
                            "markdown or additional commentary."
                        )
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],

                temperature=0.0,

                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": schema.__name__,
                        "strict": True,
                        "schema": json_schema
                    }
                },

                extra_body={
                    "provider": {
                        "require_parameters": True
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

        except APIStatusError as e:

            if e.status_code not in (
                408, 429, 500, 502, 503, 504
            ):
                raise

            if attempt == max_retries - 1:
                raise

            wait_time = (2 ** attempt) + random.uniform(0, 1)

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

            wait_time = (2 ** attempt) + random.uniform(0, 1)

            print(
                f"Connection or response validation failed "
                f"({type(e).__name__}). "
                f"Retrying in {wait_time:.2f} seconds..."
            )

            time.sleep(wait_time)
