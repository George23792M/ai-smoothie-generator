# from app.configs import config_load
import asyncio

from app.graph.smoothie_graph import build_graph
from app.configs.settings import settings


async def main():
    print("Hello from smoothie-ai-generator!")
    # config_load()

    graph = build_graph()
    print("Graph compiled successfully. Ready to execute workflow.")

    result = await graph.ainvoke(
        {
            "days": settings.smoothie.days,
            "max_calories": settings.smoothie.max_calories,
            "dietary_preferences": settings.smoothie.dietary_preferences,
            "nut_free": settings.smoothie.nut_free,
        }
    )

    print("Workflow execution completed. Final state:")
    print(result)


if __name__ == "__main__":
    asyncio.run(main())
