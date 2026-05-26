# from app.configs import config_load
import asyncio
import logging

from app.graph.smoothie_graph import build_graph
from app.configs.settings import settings


async def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )
    # config_load()

    graph = build_graph()
    print("Graph compiled successfully. Ready to execute workflow.")

    await graph.ainvoke(
        {
            "days": settings.smoothie.days,
            "max_calories": settings.smoothie.max_calories,
            "dietary_preferences": settings.smoothie.dietary_preferences,
            "nut_free": settings.smoothie.nut_free,
            "recipient_email": "michaelvennamalla@gmail.com",
            "recipient_name": "Michael Vennamalla",
            "completed_workers": 0,
        }
    )

    print("Workflow execution completed. Final state:")


if __name__ == "__main__":
    asyncio.run(main())
