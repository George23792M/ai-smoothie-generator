from langchain_openai import ChatOpenAI

# Initializing LLM with the gpt-4o-mini model and a temperature of 0.3 for more focused responses.
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)
