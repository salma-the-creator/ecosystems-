"""Configuration for the waste-detection project.

Loads settings from a local `.env` file (never committed) and validates
that everything needed for hosted Roboflow inference is present.
"""

import os
import sys

from dotenv import load_dotenv

load_dotenv()

ROBOFLOW_API_KEY = os.environ.get("ROBOFLOW_API_KEY", "").strip()
ROBOFLOW_MODEL_ID = os.environ.get("ROBOFLOW_MODEL_ID", "").strip()

# Hosted Roboflow inference endpoint. This is a CLOUD service: images are
# sent over the internet to Roboflow's servers. It does not run offline.
ROBOFLOW_API_URL = "https://serverless.roboflow.com"


class ConfigError(Exception):
    """Raised when required configuration is missing or invalid."""


def validate() -> None:
    """Check that the required settings exist.

    Exits the program with a clear, actionable message if anything is
    missing. The API key is never printed.
    """
    problems = []

    if not ROBOFLOW_API_KEY or ROBOFLOW_API_KEY == "put_your_key_here":
        problems.append(
            "ROBOFLOW_API_KEY is not set. Copy .env.example to .env and "
            "paste your real Roboflow API key into it."
        )

    if not ROBOFLOW_MODEL_ID or ROBOFLOW_MODEL_ID == "replace_with_confirmed_model_id":
        problems.append(
            "ROBOFLOW_MODEL_ID is not set. It should look like "
            "'aerial-dumping-sites/3' -- confirm the exact value on the "
            "model's Deploy page in Roboflow."
        )
    elif "/" not in ROBOFLOW_MODEL_ID:
        problems.append(
            "ROBOFLOW_MODEL_ID should be in the form 'project/version' "
            "(for example 'aerial-dumping-sites/3'). "
            f"Current value: {ROBOFLOW_MODEL_ID!r}"
        )

    if problems:
        for problem in problems:
            print(f"Configuration error: {problem}", file=sys.stderr)
        raise ConfigError("Missing or invalid configuration. See messages above.")
