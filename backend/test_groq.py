
import asyncio
from app.services.llm import get_llm_client
from app.config import get_settings


async def main():
    client = get_llm_client()

    response = await client.chat.completions.create(
        model=get_settings().llm_model,
        messages=[
            {
                "role": "user",
                "content": 'Return JSON with {"status": "working"}',
            }
        ],
        response_format={"type": "json_object"},
        temperature=0.1,
    )

    print(response.choices[0].message.content)


if __name__ == "__main__":
    asyncio.run(main())
