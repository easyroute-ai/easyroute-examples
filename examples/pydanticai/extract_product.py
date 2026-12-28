"""Extract a review-only typed product record from fictional text."""
import asyncio
import os
os.environ['PYDANTIC_AI_NO_VERSION_CHECK'] = '1'
os.environ['PYDANTIC_AI_NO_BANNER'] = '1'
from typing import Literal

import httpx
from openai import AsyncOpenAI
from pydantic import BaseModel, ConfigDict, Field
from pydantic_ai import Agent, PromptedOutput
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.profiles.openai import OpenAIModelProfile
from pydantic_ai.usage import UsageLimits

BASE_URL = "https://api.easyroute.space/v1"
MODEL = "deepseek-v4.1-flash"
FIXTURE = "SKU LAMP-04. Desk lamp, warm white. Price USD 24.90. Stock 12."
class Product(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    sku: Literal["LAMP-04"]
    name: str = Field(min_length=1, max_length=80)
    currency: Literal["USD"]
    price_cents: int = Field(ge=0, le=100000)
    stock: int = Field(ge=0, le=10000)

async def extract(*, transport=None):
    # Test transport is never permitted to receive a real credential.
    if transport is None:
        if os.getenv("EASYROUTE_ALLOW_LIVE") != "YES":
            raise RuntimeError("Live API access requires EASYROUTE_ALLOW_LIVE=YES")
        key = os.environ["EASYROUTE_API_KEY"]
        if not key.strip():
            raise RuntimeError("Empty API key")
    else:
        key = "local-test-key"
    async with httpx.AsyncClient(transport=transport, trust_env=False, follow_redirects=False, timeout=30) as http:
        async with AsyncOpenAI(base_url=BASE_URL, api_key=key, max_retries=0, http_client=http) as client:
            model = OpenAIChatModel(MODEL, provider=OpenAIProvider(openai_client=client),
                                    profile=OpenAIModelProfile(openai_chat_supports_max_completion_tokens=False))
            agent = Agent(model, output_type=PromptedOutput(Product), retries=0,
                          instructions="Extract only the facts in the fictional record. Convert price to integer cents. Never invent fields.",
                          model_settings={"max_tokens": 250})
            result = await agent.run(FIXTURE, usage_limits=UsageLimits(request_limit=1, tool_calls_limit=0))
            response = result.response
            if response.model_name != MODEL or response.finish_reason != "stop":
                raise ValueError("Unexpected response model or finish reason")
            product = result.output
            # Fixture-only local comparison, not a production data-quality guarantee.
            if product.price_cents != 2490 or product.stock != 12:
                raise ValueError("Extracted numbers do not match the fictional fixture")
            return {"review_required": True, "product": product.model_dump(), "model": response.model_name}

if __name__ == "__main__":
    import json
    print(json.dumps(asyncio.run(extract()), indent=2))
