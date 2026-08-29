from __future__ import annotations

from typing import Any, Literal

from llama_index.core.readers.base import BaseReader
from llama_index.core.schema import Document

from tooltrace import ToolTrace


class ToolTraceReader(BaseReader):
    """Load webpages as LlamaIndex Documents using the ToolTrace API.

    Each URL becomes one Document with clean Markdown as text and rich
    metadata including title, canonical URL, author, word count, and
    content hash for change detection.

    Example:
        reader = ToolTraceReader(api_key="your-key")
        docs = reader.load_data(urls=["https://example.com/blog/post-1"])
    """

    def __init__(
        self,
        api_key: str | None = None,
        render: Literal["never", "auto", "always"] = "auto",
        continue_on_error: bool = True,
    ) -> None:
        super().__init__()
        self.api_key = api_key
        self.render = render
        self.continue_on_error = continue_on_error

    def load_data(
        self,
        urls: list[str],
        **kwargs: Any,
    ) -> list[Document]:
        client = ToolTrace(api_key=self.api_key)
        documents: list[Document] = []
        try:
            for url in urls:
                try:
                    result = client.extract(
                        url,
                        render=self.render,
                        include=["markdown", "metadata", "sections"],
                    )
                    meta: dict[str, Any] = {"source": result.fetch.final_url}
                    if result.metadata:
                        if result.metadata.title:
                            meta["title"] = result.metadata.title
                        if result.metadata.canonical_url:
                            meta["canonical_url"] = result.metadata.canonical_url
                        if result.metadata.author:
                            meta["author"] = result.metadata.author
                        if result.metadata.language:
                            meta["language"] = result.metadata.language
                        if result.metadata.published_at:
                            meta["published_at"] = result.metadata.published_at
                    meta["word_count"] = result.word_count
                    meta["render_method"] = result.fetch.render_method
                    meta["content_hash"] = result.content_hash

                    content = result.markdown or result.text or ""
                    documents.append(
                        Document(text=content, metadata=meta, id_=result.content_hash)
                    )
                except Exception:
                    if not self.continue_on_error:
                        raise
        finally:
            client.close()
        return documents
