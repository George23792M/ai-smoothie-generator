from typing import List, Optional

from pydantic import BaseModel
from pydantic import Field


class Macronutrient(BaseModel):
    protein: str = Field(..., description="The amount of protein in the smoothie")
    carbohydrates: str = Field(
        ..., description="The amount of carbohydrates in the smoothie"
    )
    fats: str = Field(..., description="The amount of fats in the smoothie")
    fiber: str = Field(..., description="The amount of fiber in the smoothie")


class SmoothieRecipe(BaseModel):
    name: str = Field(..., description="The name of the smoothie recipe")
    day: int = Field(..., description="The day number in the smoothie plan")
    calories: int = Field(..., description="The calorie count for the smoothie")
    ingredients: List[str] = Field(
        default_factory=list,
        description=(
            "List of ingredients with precise culinary measurements AND exact weight/volume "
            "metrics in parentheses. Every single item MUST follow this exact template: "
            "'[Quantity] [Measurement] [Ingredient Name] ([Weight in g or Volume in ml])'. "
            "Example: '1 cup fresh spinach (30g)', '1 cup unsweetened almond milk (240ml)'."
        ),
    )
    instructions: List[str] = Field(default_factory=list)
    preparation_time: str = Field(
        ..., description="The time required to prepare the smoothie"
    )
    weight_loss_benefits: str = Field(
        ..., description="The weight loss benefits of the smoothie"
    )
    macronutrients: Macronutrient = Field(
        ..., description="The macronutrient breakdown of the smoothie"
    )


class SmoothiePlan(BaseModel):
    smoothies: List[SmoothieRecipe]

    def get_by_day(self, day: int) -> Optional[SmoothieRecipe]:
        return next(
            (smoothie for smoothie in self.smoothies if smoothie.day == day),
            None,
        )

    def replace_by_day(self, day: int, new_recipe: SmoothieRecipe) -> bool:
        """Replaces the smoothie for the given day index using a generator."""
        # Find the index of the first smoothie matching the day
        for idx, smoothie in enumerate(self.smoothies):
            if smoothie.day == day:
                self.smoothies[idx] = new_recipe
                return True
        return False

    def validate_unique_days(self) -> bool:
        days = [s.day for s in self.smoothies]
        return len(days) == len(set(days))
