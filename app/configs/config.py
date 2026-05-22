# from dotenv import load_dotenv
# import os


# def validate_key(key: str) -> None:
#     if not key:
#         raise ValueError("API key is missing. Please set the environment variable.")


# def config_load():
#     load_dotenv(override=True)
#     sendGridAPIKey = os.getenv("SENDGRID_API_KEY")
#     openAPIKey = os.getenv("OPENAI_API_KEY")
#     validate_key(sendGridAPIKey)
#     validate_key(openAPIKey)
#     print("Configuration loaded successfully.")
