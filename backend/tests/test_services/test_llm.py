"""Tests for the LLMService."""

import json

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.llm import LLMService, get_llm_service


@pytest.fixture
def llm_service():
    """Create an LLMService with a mocked OpenAI client."""
    with patch("app.services.llm.settings") as mock_settings:
        mock_settings.openai_api_key = "sk-test"
        mock_settings.openai_model = "gpt-test"
        mock_settings.max_conversation_history = 10
        mock_settings.disable_ssl_verification = True

        with patch("app.services.llm.AsyncOpenAI"):
            service = LLMService()
            service.client = MagicMock()
            service.model = "gpt-test"
    return service


class TestExtractCodeFromResponse:
    def test_python_block(self, llm_service):
        response = "Here is code:\n```python\nprint('hello')\n```"
        code = llm_service.extract_code_from_response(response)
        assert code == "print('hello')"

    def test_bare_block(self, llm_service):
        response = "Code:\n```\nx = 1\n```"
        code = llm_service.extract_code_from_response(response)
        assert code == "x = 1"

    def test_multiline_code(self, llm_service):
        response = "```python\nimport pandas as pd\ndf = pd.DataFrame()\nprint(df)\n```"
        code = llm_service.extract_code_from_response(response)
        assert "import pandas" in code
        assert "print(df)" in code

    def test_no_code_block(self, llm_service):
        response = "There is no code here, just text."
        code = llm_service.extract_code_from_response(response)
        assert code is None

    def test_first_block_extracted(self, llm_service):
        response = "```python\nfirst()\n```\ntext\n```python\nsecond()\n```"
        code = llm_service.extract_code_from_response(response)
        assert code == "first()"

    def test_strips_whitespace(self, llm_service):
        response = "```python\n  \n  print(1)  \n  \n```"
        code = llm_service.extract_code_from_response(response)
        assert code.strip() == "print(1)"


class TestStripCodeBlocks:
    def test_removes_code_block(self):
        text = "Explanation\n```python\nprint(1)\n```\nMore text"
        result = LLMService.strip_code_blocks(text)
        assert "print(1)" not in result
        assert "Explanation" in result
        assert "More text" in result

    def test_collapses_extra_newlines(self):
        text = "Before\n\n\n\n\n```python\ncode\n```\n\n\n\nAfter"
        result = LLMService.strip_code_blocks(text)
        assert "\n\n\n" not in result

    def test_no_code_blocks(self):
        text = "Just regular text"
        result = LLMService.strip_code_blocks(text)
        assert result == "Just regular text"

    def test_multiple_blocks(self):
        text = "A\n```python\ncode1\n```\nB\n```python\ncode2\n```\nC"
        result = LLMService.strip_code_blocks(text)
        assert "code1" not in result
        assert "code2" not in result
        assert "A" in result
        assert "B" in result
        assert "C" in result


class TestBuildMessages:
    def test_includes_system_prompt(self, llm_service):
        messages = llm_service._build_messages("hello", [])
        assert messages[0]["role"] == "system"
        assert "data science" in messages[0]["content"].lower()

    def test_includes_user_message_last(self, llm_service):
        messages = llm_service._build_messages("analyze this", [])
        assert messages[-1]["role"] == "user"
        assert messages[-1]["content"] == "analyze this"

    def test_includes_conversation_history(self, llm_service):
        history = [
            {"role": "user", "content": "first message"},
            {"role": "assistant", "content": "first response"},
        ]
        messages = llm_service._build_messages("second message", history)
        assert len(messages) == 4  # system + 2 history + user
        assert messages[1]["content"] == "first message"
        assert messages[2]["content"] == "first response"

    def test_truncates_long_history(self, llm_service):
        history = [{"role": "user", "content": f"msg {i}"} for i in range(20)]
        messages = llm_service._build_messages("latest", history)
        # system + 10 (MAX_CONVERSATION_HISTORY) + user = 12
        assert len(messages) == 12

    def test_file_context_in_system_prompt(self, llm_service):
        file_context = [
            {
                "filename": "data.csv",
                "file_path": "/home/user/data.csv",
                "file_metadata": {
                    "row_count": 100,
                    "column_count": 3,
                    "columns": [
                        {"name": "id", "dtype": "int64"},
                        {"name": "name", "dtype": "object"},
                    ],
                },
            }
        ]
        messages = llm_service._build_messages("analyze", [], file_context)
        system = messages[0]["content"]
        assert "data.csv" in system
        assert "/home/user/data.csv" in system
        assert "100" in system


class TestGetSystemPrompt:
    def test_base_prompt(self, llm_service):
        prompt = llm_service._get_system_prompt()
        assert "data science" in prompt.lower()
        assert "Python" in prompt

    def test_empty_file_context(self, llm_service):
        prompt = llm_service._get_system_prompt(file_context=[])
        assert "**Available Data Files:**" not in prompt

    def test_with_file_context(self, llm_service):
        file_context = [
            {
                "filename": "sales.csv",
                "file_metadata": {"row_count": 500, "column_count": 5},
            }
        ]
        prompt = llm_service._get_system_prompt(file_context=file_context)
        assert "sales.csv" in prompt
        assert "500" in prompt

    def test_file_context_with_columns(self, llm_service):
        file_context = [
            {
                "filename": "test.csv",
                "file_metadata": {
                    "row_count": 10,
                    "column_count": 2,
                    "columns": [
                        {"name": "age", "dtype": "int64"},
                        {"name": "name", "dtype": "object"},
                    ],
                },
            }
        ]
        prompt = llm_service._get_system_prompt(file_context=file_context)
        assert "`age`" in prompt
        assert "int64" in prompt


class TestValidateUserPrompt:
    @pytest.mark.asyncio
    async def test_valid_prompt(self, llm_service):
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content='{"valid": true, "reason": ""}'))
        ]
        llm_service.client.chat.completions.create = AsyncMock(return_value=mock_response)

        result = await llm_service.validate_user_prompt("Show me a histogram")
        assert result["valid"] is True

    @pytest.mark.asyncio
    async def test_invalid_prompt(self, llm_service):
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content='{"valid": false, "reason": "off-topic"}'))
        ]
        llm_service.client.chat.completions.create = AsyncMock(return_value=mock_response)

        result = await llm_service.validate_user_prompt("What's the weather?")
        assert result["valid"] is False

    @pytest.mark.asyncio
    async def test_api_failure_allows_through(self, llm_service):
        llm_service.client.chat.completions.create = AsyncMock(side_effect=Exception("API down"))
        result = await llm_service.validate_user_prompt("anything")
        assert result["valid"] is True


class TestComplete:
    @pytest.mark.asyncio
    async def test_complete(self, llm_service):
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="result text"))]
        llm_service.client.chat.completions.create = AsyncMock(return_value=mock_response)

        result = await llm_service._complete([{"role": "user", "content": "hi"}])
        assert result == "result text"

    @pytest.mark.asyncio
    async def test_complete_empty_content(self, llm_service):
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content=None))]
        llm_service.client.chat.completions.create = AsyncMock(return_value=mock_response)

        result = await llm_service._complete([{"role": "user", "content": "hi"}])
        assert result == ""


class TestGenerateErrorFix:
    @pytest.mark.asyncio
    async def test_returns_extracted_code(self, llm_service):
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content="Fixed:\n```python\nprint('fixed')\n```"))
        ]
        llm_service.client.chat.completions.create = AsyncMock(return_value=mock_response)

        result = await llm_service.generate_error_fix(
            "print(x)", "NameError: name 'x' is not defined", "print x"
        )
        assert result == "print('fixed')"

    @pytest.mark.asyncio
    async def test_returns_full_response_when_no_code_block(self, llm_service):
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="No code block here"))]
        llm_service.client.chat.completions.create = AsyncMock(return_value=mock_response)

        result = await llm_service.generate_error_fix("x", "error", "request")
        assert result == "No code block here"


class TestGenerateCodeExplanation:
    @pytest.mark.asyncio
    async def test_returns_explanation(self, llm_service):
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content="This code prints hello world."))
        ]
        llm_service.client.chat.completions.create = AsyncMock(return_value=mock_response)

        result = await llm_service.generate_code_explanation("print('hello world')")
        assert "hello world" in result


class TestSuggestNextSteps:
    @pytest.mark.asyncio
    async def test_json_response(self, llm_service):
        suggestions = ["Step 1", "Step 2", "Step 3"]
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content=json.dumps(suggestions)))]
        llm_service.client.chat.completions.create = AsyncMock(return_value=mock_response)

        result = await llm_service.suggest_next_steps([])
        assert result == suggestions

    @pytest.mark.asyncio
    async def test_fallback_parsing(self, llm_service):
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content="- Step A\n- Step B\n- Step C"))
        ]
        llm_service.client.chat.completions.create = AsyncMock(return_value=mock_response)

        result = await llm_service.suggest_next_steps([])
        assert len(result) > 0


class TestGenerateCode:
    @pytest.mark.asyncio
    async def test_non_streaming(self, llm_service):
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="```python\nprint(1)\n```"))]
        llm_service.client.chat.completions.create = AsyncMock(return_value=mock_response)
        result = await llm_service.generate_code("analyze data", [], stream=False)
        assert "print" in result

    @pytest.mark.asyncio
    async def test_streaming(self, llm_service):
        result = llm_service.generate_code("analyze data", [], stream=True)
        assert result is not None


class TestStreamCompletion:
    @pytest.mark.asyncio
    async def test_stream(self, llm_service):
        chunk1 = MagicMock()
        chunk1.choices = [MagicMock(delta=MagicMock(content="hello"))]
        chunk2 = MagicMock()
        chunk2.choices = [MagicMock(delta=MagicMock(content=" world"))]
        chunk3 = MagicMock()
        chunk3.choices = [MagicMock(delta=MagicMock(content=None))]

        async def fake_stream():
            for chunk in [chunk1, chunk2, chunk3]:
                yield chunk

        llm_service.client.chat.completions.create = AsyncMock(return_value=fake_stream())

        msgs = [{"role": "user", "content": "test"}]
        collected = []
        async for token in llm_service._stream_completion(msgs):
            collected.append(token)
        assert "".join(collected) == "hello world"


class TestGetSystemPromptSummaryStats:
    def test_summary_stats(self, llm_service):
        file_context = [
            {
                "filename": "data.csv",
                "file_path": "/home/user/data.csv",
                "mime_type": "text/csv",
                "file_metadata": {
                    "row_count": 100,
                    "column_count": 3,
                    "columns": [{"name": "a", "dtype": "int64"}],
                    "summary_stats": {"a": {"mean": 5.0}},
                },
            }
        ]
        prompt = llm_service._get_system_prompt(file_context)
        assert "Summary statistics available" in prompt


class TestSuggestNextStepsEmpty:
    @pytest.mark.asyncio
    async def test_empty_response(self, llm_service):
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content='["suggestion 1", "suggestion 2"]'))
        ]
        llm_service.client.chat.completions.create = AsyncMock(return_value=mock_response)

        result = await llm_service.suggest_next_steps([])
        assert isinstance(result, list)
        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_returns_empty_list(self, llm_service):
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="42"))]
        llm_service.client.chat.completions.create = AsyncMock(return_value=mock_response)

        result = await llm_service.suggest_next_steps([])
        assert result == []


class TestSingleton:
    def test_get_llm_service(self):
        with patch("app.services.llm._llm_service", None):
            with patch("app.services.llm.settings") as mock_settings:
                mock_settings.openai_api_key = "sk-test"
                mock_settings.openai_model = "gpt-test"
                mock_settings.max_conversation_history = 10
                mock_settings.disable_ssl_verification = True
                service = get_llm_service()
                assert isinstance(service, LLMService)
