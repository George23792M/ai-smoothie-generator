from app.config import config_load
from app.agents.recipe import generate_smoothie_recipe


def main():
    print("Hello from smoothie-ai-generator!")
    config_load()

    recipe_output = generate_smoothie_recipe()
    print("\nGenerated smoothie recipe:\n")
    print(recipe_output)


if __name__ == "__main__":
    main()
