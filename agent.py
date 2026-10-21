import asyncio
import os

from dotenv import load_dotenv
from browser_use import Agent, ChatGoogle


# Read private settings from .env
load_dotenv()


async def main():
    # Stop early if the API key is missing.
    if not os.getenv("GOOGLE_API_KEY"):
        raise RuntimeError(
            "GOOGLE_API_KEY missing. Check your .env file."
        )

    # Connect the AI model.
    llm = ChatGoogle(model="gemini-3.8-flash")

    # Give the AI a small, read-only browser task.
    agent = Agent(
        task=(
            "Open https://example.com. "
            "Read the page title and the main heading. "
            "Explain what the page is about in simple Telugu. "
            "This is a read-only test. "
            "Do not click links, log in, submit forms, "
            "upload or download files, make purchases, "
            "or change anything on the website."
        ),
        llm=llm,
    )

    # Run the agent and print its result.
    result = await agent.run()

    print("\n===== AI AGENT RESULT =====\n")
    print(result)


if __name__ == "__main__":
    asyncio.run(main())