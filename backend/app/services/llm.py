"""OpenAI LLM service for code generation"""

import json
import httpx
from typing import AsyncIterator, Dict, List, Any, Optional
from openai import AsyncOpenAI
from openai.types.chat import ChatCompletionMessageParam

from app.config import settings


class LLMService:
    """Service for interacting with OpenAI API to generate data analysis code"""

    def __init__(self):
        """Initialize OpenAI client"""
        # Create httpx client with SSL verification disabled (for development only)
        http_client = httpx.AsyncClient(verify=False)
        self.client = AsyncOpenAI(api_key=settings.openai_api_key, http_client=http_client)
        self.model = settings.openai_model

    def generate_code(
        self,
        user_message: str,
        conversation_history: List[Dict[str, str]],
        file_context: Optional[List[Dict[str, Any]]] = None,
        stream: bool = False,
    ):
        """
        Generate Python code based on user request and context.

        Args:
            user_message: Current user request
            conversation_history: Previous messages in the conversation
            file_context: List of uploaded files with metadata (schema, columns, etc.)
            stream: Whether to stream the response token-by-token

        Returns:
            Async iterator if streaming=True, or awaitable string if streaming=False
        """
        messages = self._build_messages(user_message, conversation_history, file_context)

        if stream:
            return self._stream_completion(messages)
        else:
            return self._complete(messages)

    async def _complete(self, messages: List[ChatCompletionMessageParam]) -> str:
        """Get complete response from OpenAI"""
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.7,
            max_tokens=2000,
        )
        return response.choices[0].message.content or ""

    async def _stream_completion(
        self, messages: List[ChatCompletionMessageParam]
    ) -> AsyncIterator[str]:
        """Stream response from OpenAI token-by-token"""
        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.7,
            max_tokens=2000,
            stream=True,
        )

        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    def _build_messages(
        self,
        user_message: str,
        conversation_history: List[Dict[str, str]],
        file_context: Optional[List[Dict[str, Any]]] = None,
    ) -> List[ChatCompletionMessageParam]:
        """
        Build message list for OpenAI API including system prompt and context.

        Args:
            user_message: Current user request
            conversation_history: Previous messages (role, content)
            file_context: File metadata for context

        Returns:
            List of messages formatted for OpenAI API
        """
        messages: List[ChatCompletionMessageParam] = []

        # Add system prompt
        system_prompt = self._get_system_prompt(file_context)
        messages.append({"role": "system", "content": system_prompt})

        # Add conversation history (limit to last 10 messages to avoid token limits)
        recent_history = (
            conversation_history[-10:] if len(conversation_history) > 10 else conversation_history
        )
        for msg in recent_history:
            messages.append({"role": msg["role"], "content": msg["content"]})

        # Add current user message
        messages.append({"role": "user", "content": user_message})

        return messages

    def _get_system_prompt(self, file_context: Optional[List[Dict[str, Any]]] = None) -> str:
        """
        Generate system prompt with available data context.

        Args:
            file_context: List of uploaded files with metadata

        Returns:
            System prompt string
        """
        base_prompt = """You are an expert data science assistant specialized in generating Python code for data analysis and visualization.

Your role is to:
1. Understand user requests for data analysis, visualization, and statistical operations
2. Generate clean, efficient, and well-documented Python code
3. Use appropriate libraries (pandas, numpy, matplotlib, plotly, seaborn, scipy, scikit-learn)
4. Handle errors gracefully and provide helpful explanations
5. Create beautiful, informative visualizations

Code generation guidelines:
- Always import necessary libraries at the top
- Use descriptive variable names
- Add comments to explain complex operations
- Save plots to files (PNG/SVG format) instead of showing them
- Handle missing data and edge cases
- Return meaningful results or summaries
- Use appropriate statistical methods and visualizations

Output format:
- Provide executable Python code in a code block
- Add a brief explanation before the code
- Mention any assumptions or limitations"""

        # Add file context if available
        if file_context and len(file_context) > 0:
            context_section = "\n\n**Available Data Files:**\n"
            for file_info in file_context:
                context_section += f"\n- **{file_info.get('filename', 'Unknown')}**"

                metadata = file_info.get("file_metadata", {})
                if metadata:
                    context_section += f"\n  - Rows: {metadata.get('row_count', 'unknown')}"
                    context_section += f"\n  - Columns: {metadata.get('column_count', 'unknown')}"

                    if "columns" in metadata:
                        columns = metadata.get("columns", [])
                        if columns and isinstance(columns, list):
                            context_section += "\n  - Column names and types:"
                            for col_info in columns:
                                col_name = col_info.get("name", "unknown")
                                col_type = col_info.get("dtype", "unknown")
                                context_section += f"\n    - `{col_name}`: {col_type}"

                    if "summary_stats" in metadata:
                        context_section += "\n  - Summary statistics available"

            context_section += "\n\nWhen writing code, use these exact filenames and column names. Load data files using pandas with appropriate methods (read_csv, read_excel, etc.)."

            base_prompt += context_section

        return base_prompt

    async def extract_code_from_response(self, response: str) -> Optional[str]:
        """
        Extract Python code from LLM response.

        Looks for code blocks marked with ```python or ``` and extracts the code.

        Args:
            response: Full LLM response text

        Returns:
            Extracted Python code or None if no code found
        """
        # Try to find code block with python marker
        if "```python" in response:
            start = response.find("```python") + 9
            end = response.find("```", start)
            if end != -1:
                return response[start:end].strip()

        # Try to find generic code block
        if "```" in response:
            start = response.find("```") + 3
            end = response.find("```", start)
            if end != -1:
                code = response[start:end].strip()
                # Remove language identifier if present at the start
                if code.startswith("python\n"):
                    code = code[7:]
                return code

        return None

    async def generate_error_fix(
        self,
        original_code: str,
        error_message: str,
        user_request: str,
        file_context: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        """
        Generate fixed code based on execution error.

        Args:
            original_code: Code that produced the error
            error_message: Error message from execution
            user_request: Original user request
            file_context: File metadata for context

        Returns:
            Fixed Python code
        """
        error_fix_prompt = f"""The following code produced an error. Please fix it.

**Original Request:** {user_request}

**Code that failed:**
```python
{original_code}
```

**Error:**
```
{error_message}
```

Please provide corrected code that fixes this error. Explain what was wrong and how you fixed it."""

        messages = self._build_messages(
            error_fix_prompt, conversation_history=[], file_context=file_context
        )

        response = await self._complete(messages)
        code = await self.extract_code_from_response(response)
        return code if code else response

    async def generate_code_explanation(self, code: str) -> str:
        """
        Generate a natural language explanation of what the code does.

        Args:
            code: Python code to explain

        Returns:
            Natural language explanation
        """
        messages: List[ChatCompletionMessageParam] = [
            {
                "role": "system",
                "content": "You are a helpful assistant that explains Python code in clear, simple terms.",
            },
            {"role": "user", "content": f"Explain what this code does:\n\n```python\n{code}\n```"},
        ]

        return await self._complete(messages)

    async def suggest_next_steps(
        self,
        conversation_history: List[Dict[str, str]],
        file_context: Optional[List[Dict[str, Any]]] = None,
    ) -> List[str]:
        """
        Suggest next analysis steps based on conversation history.

        Args:
            conversation_history: Previous messages in the conversation
            file_context: File metadata for context

        Returns:
            List of suggested next steps
        """
        suggestion_prompt = """Based on our conversation and the data available, suggest 3-5 logical next steps for analysis. 
        
Format your response as a JSON array of strings, for example:
["Explore correlation between variables", "Check for outliers", "Create distribution plots"]"""

        messages = self._build_messages(
            suggestion_prompt, conversation_history=conversation_history, file_context=file_context
        )

        response = await self._complete(messages)

        try:
            # Try to parse JSON response
            suggestions = json.loads(response)
            if isinstance(suggestions, list):
                return suggestions
        except json.JSONDecodeError:
            # Fall back to parsing line by line
            lines = response.strip().split("\n")
            suggestions = [
                line.strip('- "[]').strip()
                for line in lines
                if line.strip()
                and not line.strip().startswith("[")
                and not line.strip().endswith("]")
            ]
            return suggestions[:5]  # Limit to 5 suggestions

        return []


# Singleton instance
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """Get or create LLM service singleton"""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
