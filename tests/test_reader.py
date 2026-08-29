from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from tooltrace_llamaindex.readers import ToolTraceReader


def _build_extract_result():
    from tooltrace.types import ExtractResponse, FetchInfo, Metadata

    return ExtractResponse(
        fetch=FetchInfo(
            requested_url="https://example.com",
            final_url="https://example.com",
            status_code=200,
            content_type="text/html",
            bytes_downloaded=5000,
            elapsed_ms=250,
            redirects=0,
            render_method="static",
        ),
        mode="structured",
        word_count=150,
        content_hash="abc123",
        markdown="# Hello\n\nWorld",
        metadata=Metadata(
            title="Example Page",
            description="A test page",
            canonical_url="https://example.com",
            language="en",
            author="Test Author",
            published_at="2026-01-01",
        ),
    )


class TestToolTraceReader:
    def test_load_single_url(self):
        reader = ToolTraceReader(api_key="test-key")
        with patch("tooltrace_llamaindex.readers.ToolTrace") as MockClient:
            instance = MockClient.return_value
            instance.extract.return_value = _build_extract_result()
            instance.close = MagicMock()

            docs = reader.load_data(urls=["https://example.com"])

            assert len(docs) == 1
            assert docs[0].text == "# Hello\n\nWorld"
            assert docs[0].metadata["title"] == "Example Page"
            assert docs[0].metadata["source"] == "https://example.com"
            assert docs[0].metadata["word_count"] == 150
            assert docs[0].metadata["author"] == "Test Author"
            assert docs[0].metadata["content_hash"] == "abc123"
            assert docs[0].id_ == "abc123"
            instance.close.assert_called_once()

    def test_load_multiple_urls(self):
        reader = ToolTraceReader(api_key="test-key")
        with patch("tooltrace_llamaindex.readers.ToolTrace") as MockClient:
            instance = MockClient.return_value
            instance.extract.return_value = _build_extract_result()
            instance.close = MagicMock()

            docs = reader.load_data(urls=["https://a.com", "https://b.com"])

            assert len(docs) == 2
            assert instance.extract.call_count == 2

    def test_continue_on_error_true(self):
        reader = ToolTraceReader(api_key="test-key", continue_on_error=True)
        with patch("tooltrace_llamaindex.readers.ToolTrace") as MockClient:
            instance = MockClient.return_value
            instance.extract.side_effect = [
                Exception("API error"),
                _build_extract_result(),
            ]
            instance.close = MagicMock()

            docs = reader.load_data(urls=["https://fail.com", "https://ok.com"])

            assert len(docs) == 1

    def test_continue_on_error_false(self):
        reader = ToolTraceReader(api_key="test-key", continue_on_error=False)
        with patch("tooltrace_llamaindex.readers.ToolTrace") as MockClient:
            instance = MockClient.return_value
            instance.extract.side_effect = Exception("API error")
            instance.close = MagicMock()

            with pytest.raises(Exception, match="API error"):
                reader.load_data(urls=["https://fail.com"])

    def test_render_parameter(self):
        reader = ToolTraceReader(api_key="test-key", render="always")
        with patch("tooltrace_llamaindex.readers.ToolTrace") as MockClient:
            instance = MockClient.return_value
            instance.extract.return_value = _build_extract_result()
            instance.close = MagicMock()

            reader.load_data(urls=["https://example.com"])

            call_kwargs = instance.extract.call_args
            assert call_kwargs.kwargs.get("render") == "always" or call_kwargs[1].get("render") == "always"

    def test_document_id_uses_content_hash(self):
        reader = ToolTraceReader(api_key="test-key")
        with patch("tooltrace_llamaindex.readers.ToolTrace") as MockClient:
            instance = MockClient.return_value
            instance.extract.return_value = _build_extract_result()
            instance.close = MagicMock()

            docs = reader.load_data(urls=["https://example.com"])

            assert docs[0].id_ == "abc123"
