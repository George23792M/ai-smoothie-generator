from typing import List, Optional

from pydantic import BaseModel, Field


class GroceryItem(BaseModel):
    name: str = Field(..., description="Normalized grocery item name")
    category: str = Field(..., description="High-level grocery aisle category")
    quantity: Optional[str] = Field(
        default=None,
        description="Human-readable quantity summary, if available",
    )
    source_days: List[int] = Field(
        default_factory=list,
        description="The smoothie days that contributed this grocery item",
    )
    source_recipes: List[str] = Field(
        default_factory=list,
        description="The smoothie names that contributed this grocery item",
    )
    source_ingredients: List[str] = Field(
        default_factory=list,
        description="Original ingredient strings used to build this item",
    )


class GroceryList(BaseModel):
    items: List[GroceryItem] = Field(default_factory=list)
