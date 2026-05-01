from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from app.agents.PromptLoader import PromptLoader

# Initializing LLM with the gpt-4o-mini model and a temperature of 0.3 for more focused responses.
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)


# AGENT 1: Recipe Generator
def generate_smoothie_recipe() -> str:

    prompt_template = PromptLoader.load_prompt("smoothie_plan.md")

    nutrition_chain = prompt_template | llm | StrOutputParser()

    recipe_output = nutrition_chain.invoke(
        {"days": 7, "max_calories": 500, "dietary_preferences": None}
    )
    return recipe_output
