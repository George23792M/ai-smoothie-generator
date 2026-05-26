from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from typing import Optional

from app.models.smoothie import Macronutrient, SmoothieRecipe


def _load_duplicate_validation_node():
    module_path = Path(__file__).resolve().parents[1] / "app" / "nodes" / "duplicate_validation_node.py"
    spec = spec_from_file_location("duplicate_validation_node", module_path)
    assert spec is not None and spec.loader is not None
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.duplicate_validation_node


duplicate_validation_node = _load_duplicate_validation_node()


def _recipe(
    *,
    day: int,
    name: str,
    ingredients: list[str],
    instructions: Optional[list[str]] = None,
) -> SmoothieRecipe:
    return SmoothieRecipe(
        name=name,
        day=day,
        calories=450,
        ingredients=ingredients,
        instructions=instructions or ["Blend and serve."],
        preparation_time="5 minutes",
        weight_loss_benefits="Example benefit text.",
        macronutrients=Macronutrient(
            protein="25g",
            carbohydrates="45g",
            fats="10g",
            fiber="12g",
        ),
    )


def test_duplicate_validation_passes_for_unique_plan():
    state = {
        "days": 2,
        "raw_recipes": [
            _recipe(
                day=1,
                name="Green Detox Smoothie",
                ingredients=["1 cup spinach (30g)", "1 cup almond milk (240ml)"],
            ),
            _recipe(
                day=2,
                name="Berry Bliss Smoothie",
                ingredients=["1 cup strawberries (150g)", "1 cup almond milk (240ml)"],
            ),
        ],
    }

    result = duplicate_validation_node(state)

    assert result["validation_passed"] is True
    assert result["validation_errors"] == []
    assert result["smoothie_plan"].smoothies[0].day == 1


def test_duplicate_validation_fails_on_empty_recipes():
    result = duplicate_validation_node({"days": 2, "raw_recipes": []})

    assert result["validation_passed"] is False
    assert result["validation_errors"][0]["error"] == "no_recipes_generated"


def test_duplicate_validation_fails_on_duplicate_name():
    state = {
        "days": 2,
        "raw_recipes": [
            _recipe(
                day=1,
                name="Green Detox Smoothie",
                ingredients=["1 cup spinach (30g)", "1 cup almond milk (240ml)"],
            ),
            _recipe(
                day=2,
                name=" green detox smoothie ",
                ingredients=["1 cup strawberries (150g)", "1 cup almond milk (240ml)"],
            ),
        ],
    }

    result = duplicate_validation_node(state)

    assert result["validation_passed"] is False
    assert any(error["error"] == "duplicate_name" for error in result["validation_errors"])


def test_duplicate_validation_fails_on_duplicate_ingredient_profile():
    state = {
        "days": 2,
        "raw_recipes": [
            _recipe(
                day=1,
                name="Green Detox Smoothie",
                ingredients=["1 cup spinach (30g)", "1 cup almond milk (240ml)"],
            ),
            _recipe(
                day=2,
                name="Berry Bliss Smoothie",
                ingredients=["1 cup almond milk (240ml)", "1 cup spinach (30g)"],
            ),
        ],
    }

    result = duplicate_validation_node(state)

    assert result["validation_passed"] is False
    assert any(
        error["error"] == "duplicate_ingredient_profile"
        for error in result["validation_errors"]
    )


def test_duplicate_validation_fails_on_duplicate_day():
    state = {
        "days": 2,
        "raw_recipes": [
            _recipe(
                day=1,
                name="Green Detox Smoothie",
                ingredients=["1 cup spinach (30g)", "1 cup almond milk (240ml)"],
            ),
            _recipe(
                day=1,
                name="Berry Bliss Smoothie",
                ingredients=["1 cup strawberries (150g)", "1 cup almond milk (240ml)"],
            ),
        ],
    }

    result = duplicate_validation_node(state)

    assert result["validation_passed"] is False
    assert any(error["error"] == "duplicate_day" for error in result["validation_errors"])


def test_duplicate_validation_fails_on_missing_name():
    state = {
        "days": 1,
        "raw_recipes": [
            _recipe(
                day=1,
                name="   ",
                ingredients=["1 cup spinach (30g)", "1 cup almond milk (240ml)"],
            )
        ],
    }

    result = duplicate_validation_node(state)

    assert result["validation_passed"] is False
    assert any(error["error"] == "missing_name" for error in result["validation_errors"])


def test_duplicate_validation_fails_on_missing_ingredients():
    state = {
        "days": 1,
        "raw_recipes": [
            _recipe(
                day=1,
                name="Green Detox Smoothie",
                ingredients=[],
            )
        ],
    }

    result = duplicate_validation_node(state)

    assert result["validation_passed"] is False
    assert any(
        error["error"] == "missing_ingredients" for error in result["validation_errors"]
    )


def test_duplicate_validation_fails_on_day_count_mismatch():
    state = {
        "days": 2,
        "raw_recipes": [
            _recipe(
                day=1,
                name="Green Detox Smoothie",
                ingredients=["1 cup spinach (30g)", "1 cup almond milk (240ml)"],
            )
        ],
    }

    result = duplicate_validation_node(state)

    assert result["validation_passed"] is False
    assert any(
        error["error"] == "day_count_mismatch" for error in result["validation_errors"]
    )
