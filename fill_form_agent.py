import asyncio
import os

from dotenv import load_dotenv
from browser_use import Agent, ChatGoogle

load_dotenv()


async def main():
    if not os.getenv("GOOGLE_API_KEY"):
        raise RuntimeError(
            "GOOGLE_API_KEY missing. Check your .env file."
        )

    llm = ChatGoogle(model="gemini-3.8-flash")

    agent = Agent(
        task=(
            "Open only this local practice page: "
            "http://127.0.0.1:8000/practice_form.html. "

            "Fill the Full name field with: Demo Student. "
            "Fill the Email field with: "
            "demo.student@example.com. "
            "Fill the Skills field with: "
            "Python, Java, Web Development. "

            "Verify that all three visible fields contain "
            "exactly the requested values. "

            "Do not click any buttons. "
            "Do not submit any form. "
            "Do not navigate to other websites. "
            "Do not log in, upload files, or make purchases. "
            "Return the verification results in simple Telugu."
        ),
        llm=llm,
    )

    result = await agent.run()

    print("\n===== PRACTICE FORM RESULT =====")
    print(result)


if __name__ == "__main__":
    asyncio.run(main())