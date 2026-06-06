"""Streamlit HMI for LLM Conductor."""

import httpx
import streamlit as st

from src.core.config import settings


def main() -> None:
    """Render the LLM Conductor dashboard."""
    st.set_page_config(page_title="LLM Conductor", layout="wide")
    st.title("LLM Conductor")

    st.subheader("API health")
    if st.button("Check API health"):
        try:
            response = httpx.get(f"{settings.api_base_url}/health", timeout=5.0)
            response.raise_for_status()
            st.success(response.json())
        except httpx.HTTPError as exc:
            st.error(f"API unreachable: {exc}")


if __name__ == "__main__":
    main()
