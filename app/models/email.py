from pydantic import BaseModel, Field


class CoachEmailContent(BaseModel):
    recipient_name: str = Field(
        description="The full name of the client receiving the email. Ensure correct spelling."
    )
    subject: str = Field(
        description="A compelling, personalized subject line that mentions smoothies or health goals."
    )
    body: str = Field(
        description="The main message explaining the details and benefits of their new smoothie plan."
    )
    greeting: str = Field(
        description="A warm, professional opening (e.g., 'Hi [Name],' or 'Hello [Name],')."
    )
    motivational_quote: str = Field(
        description="An inspiring quote about health, persistence, or wellness to encourage the client."
    )
    closing_message: str = Field(
        description="A supportive sign-off with a call to action or encouragement for the week ahead."
    )
