from langchain_core.prompts import PromptTemplate

from app.models.email import CoachEmailContent
from app.services.llm_service import llm
from app.utils.prompt_loader import PromptLoader


class CoachEmailAgent:

    def __init__(self):
        # Configure the structured LLM once during initialization
        self.structured_llm = llm.with_structured_output(CoachEmailContent)

    def generate_email(
        self, recipient_name: str, smoothie_plan: str, coach_name: str
    ) -> CoachEmailContent:
        # Load the prompt
        prompt_template = PromptLoader.load_prompt("coach_email.md")
        # Configure the structured output chain
        chain = prompt_template | self.structured_llm

        return chain.invoke(
            {
                "recipient_name": recipient_name,
                "smoothie_plan": smoothie_plan,
                "coach_name": coach_name,
            }
        )
