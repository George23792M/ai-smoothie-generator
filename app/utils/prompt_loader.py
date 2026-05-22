from pathlib import Path
from langchain_core.prompts import PromptTemplate


class PromptLoader:
    """Utility class to load and manage prompts for the agents."""

    @staticmethod
    def load_prompt(file_name: str) -> PromptTemplate:
        """Load a prompt from a markdown file."""
        app_root = Path(__file__).parent.parent

        prompt_path = (app_root / "prompts" / file_name).resolve()

        if not prompt_path.exists():
            raise FileNotFoundError(f"Prompt file not found: {prompt_path.resolve()}")

        if not prompt_path.is_file():
            raise FileNotFoundError(
                f"Prompt path is not a file: {prompt_path.resolve()}"
            )

        try:
            template = prompt_path.read_text(encoding="utf-8").strip()

            if not template:
                raise ValueError(f"Prompt file is empty: {prompt_path.resolve()}")

            return PromptTemplate.from_template(template)
        except Exception as e:
            raise RuntimeError(
                f"Error loading prompt from {prompt_path.resolve()}: {str(e)}"
            )
