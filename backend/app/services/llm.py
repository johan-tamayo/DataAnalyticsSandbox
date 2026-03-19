"""OpenAI LLM service for code generation"""

import json
import re
import httpx
from typing import AsyncIterator, Dict, List, Any, Optional
from openai import AsyncOpenAI
from openai.types.chat import ChatCompletionMessageParam

from app.config import settings

MAX_CONVERSATION_HISTORY = settings.max_conversation_history


class LLMService:
    """Service for interacting with OpenAI API to generate data analysis code"""

    def __init__(self):
        """Initialize OpenAI client"""
        http_client = httpx.AsyncClient(verify=not settings.disable_ssl_verification)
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
            max_completion_tokens=4096,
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
            max_completion_tokens=4096,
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

        recent_history = (
            conversation_history[-MAX_CONVERSATION_HISTORY:]
            if len(conversation_history) > MAX_CONVERSATION_HISTORY
            else conversation_history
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
- Display plots using plt.show() for matplotlib/seaborn -- DO NOT use plt.savefig()
- For plotly, use fig.show() -- DO NOT write to files
- Use print() for short text summaries and scalar statistics
- For displaying dataframes and tables as visual previews, use display(df) (IPython rich display). For large frames, use display(df.head(50))
- When the user explicitly asks for a CSV file, exportable data, or downloadable data, save ONLY a CSV file: df.to_csv("/home/user/outputs/<descriptive_name>.csv", index=False) and print a confirmation message. Do NOT also call display(df) — the CSV artifact is sufficient. Always create the directory first with `import os; os.makedirs("/home/user/outputs", exist_ok=True)`
- When the user does NOT ask for a specific file format, use display(df) for table output
- Handle missing data and edge cases
- Data files are pre-loaded in the sandbox. Use ONLY the exact file paths listed in the "Available Data Files" section below (e.g. /home/user/data.csv). Never invent or modify filenames.
- Use appropriate statistical methods and visualizations

Output format:
- First, write a brief 1-3 sentence explanation of what you will do (NO code here)
- Then provide ALL executable Python code in a single ```python code block
- Do NOT repeat or reference the code outside the code block
- Do NOT add any explanation after the code block
- Mention assumptions or limitations in the explanation before the code"""

        if file_context and len(file_context) > 0:
            context_section = "\n\n**Available Data Files:**\n"
            for file_info in file_context:
                fname = file_info.get("filename", "unknown")
                fpath = file_info.get("file_path", f"/home/user/{fname}")
                context_section += f"\n- **{fname}** → load with path `{fpath}`"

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

            context_section += (
                "\n\n**IMPORTANT:** Use ONLY the exact file paths shown above "
                "(e.g. `/home/user/filename.csv`). Do NOT modify or prefix the filenames."
            )

            base_prompt += context_section

        return base_prompt

    async def validate_user_prompt(
        self,
        user_message: str,
        file_context: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Pre-flight check: classify whether the user message is a valid
        data-analysis request for the available files.

        Returns {"valid": bool, "reason": str}
        """
        filenames = [
            f.get("filename", f.get("original_filename", "unknown")) for f in (file_context or [])
        ]
        messages: List[ChatCompletionMessageParam] = [
            {
                "role": "system",
                "content": (
                    "You are a classifier. Determine if the user's message is a valid request "
                    "for data analysis, visualization, statistics, data manipulation, or a "
                    "follow-up question about previous analysis results on the provided files. "
                    'Respond with JSON only: {"valid": true/false, "reason": "..."}\n'
                    "Return valid=true for any data-related request. "
                    "Return valid=false only for clearly off-topic requests like weather, jokes, "
                    "general knowledge, etc."
                ),
            },
            {
                "role": "user",
                "content": f"Files available: {json.dumps(filenames)}\n\nUser message: {user_message}",
            },
        ]
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0,
                max_completion_tokens=150,
                response_format={"type": "json_object"},
            )
            result = json.loads(response.choices[0].message.content or '{"valid": true}')
            return result
        except Exception:
            # On failure, allow the request through
            return {"valid": True, "reason": ""}

    def extract_code_from_response(self, response: str) -> Optional[str]:
        """Extract Python code from the first fenced code block in the LLM response."""
        match = re.search(r"```(?:python)?\s*\n(.*?)```", response, re.DOTALL)
        if match:
            return match.group(1).strip()
        return None

    @staticmethod
    def strip_code_blocks(response: str) -> str:
        """Remove fenced code blocks from the response text.

        Used to produce a clean explanation message when code is
        displayed separately by the CodeOutput component.
        """
        stripped = re.sub(r"```[\w]*\n[\s\S]*?```", "", response)
        stripped = re.sub(r"\n{3,}", "\n\n", stripped)
        return stripped.strip()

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
        code = self.extract_code_from_response(response)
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
