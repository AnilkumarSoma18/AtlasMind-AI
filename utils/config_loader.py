"""Shared configuration loader reading from config.json, environment variables, and Streamlit secrets."""

import json
import os
from typing import Any, Dict
from dotenv import load_dotenv

load_dotenv()

CONFIG_FILE = "config.json"


def load_config() -> Dict[str, Any]:
    """Load runtime configuration from config.json if present."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def save_config(data: Dict[str, Any]) -> None:
    """Persist runtime configuration to config.json."""
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def get_setting(key: str, default: str = "") -> str:
    """Retrieve a setting from config.json, environment variables, or Streamlit secrets."""
    config = load_config()
    val = config.get(key)
    if val is not None and str(val).strip() != "":
        return str(val).strip()

    env_val = os.getenv(key)
    if env_val is not None and str(env_val).strip() != "":
        return str(env_val).strip()

    try:
        import streamlit as st

        if hasattr(st, "secrets") and key in st.secrets:
            sec_val = st.secrets[key]
            if sec_val is not None and str(sec_val).strip() != "":
                return str(sec_val).strip()
    except Exception:
        pass

    return default
