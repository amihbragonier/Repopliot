"""Claude API implementation."""

from typing import Optional

import anthropic

from app.llm.base import BaseLLM, LLMResponse


class ClaudeLLM(BaseLLM):
    """Claude API client."""

    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20241022"):
        self.client = anthropic.AsyncAnthropic(api_key=api_key)
        self.model = model

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 4096,
        **kwargs,
    ) -> LLMResponse:
        response = await self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system_prompt or "You are a helpful code review assistant.",
            messages=[{"role": "user", "content": prompt}],
        )

        return LLMResponse(
            content=response.content[0].text,
            model=self.model,
            provider="claude",
            usage={
                "prompt_tokens": response.usage.input_tokens,
                "completion_tokens": response.usage.output_tokens,
                "total_tokens": response.usage.input_tokens + response.usage.output_tokens,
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
        response = await self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system_prompt or "You are a helpful code review assistant.",
            messages=messages,
        )

        return LLMResponse(
            content=response.content[0].text,
            model=self.model,
            provider="claude",
            usage={
                "prompt_tokens": response.usage.input_tokens,
                "completion_tokens": response.usage.output_tokens,
                "total_tokens": response.usage.input_tokens + response.usage.output_tokens,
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
