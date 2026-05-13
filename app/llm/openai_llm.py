"""OpenAI API implementation."""

from typing import Optional

from openai import AsyncOpenAI

from app.llm.base import BaseLLM, LLMResponse


class OpenAILLM(BaseLLM):
    """OpenAI API client."""

    def __init__(self, api_key: str, model: str = "gpt-4o"):
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 4096,
        **kwargs,
    ) -> LLMResponse:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return LLMResponse(
            content=response.choices[0].message.content,
            model=self.model,
            provider="openai",
            usage={
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            },
        )

    async def generate_with_context(
        self,
        messages: list[dict[str, str]],
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 4096,
        **kwargs,
    ) -> LLMResponse:
        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=full_messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return LLMResponse(
            content=response.choices[0].message.content,
            model=self.model,
            provider="openai",
            usage={
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            },
        )

    async def analyze_code(
        self,
        code: str,
        instruction: str,
        context: Optional[str] = None,
        **kwargs,
    ) -> LLMResponse:
        system = """You are an expert code reviewer. Analyze the provided code
according to the instruction. Be specific and cite line numbers.
Format your response as structured analysis."""

        prompt = f"""## Instruction
{instruction}

## Code to Analyze
```
{code}
```

{f"## Additional Context{chr(10)}{context}" if context else ""}

Provide your analysis with specific line references and evidence."""

        return await self.generate(prompt, system_prompt=system, temperature=0.1)
