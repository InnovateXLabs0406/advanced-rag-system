from app.core.config import Settings
from app.modules.generation.providers.litellm import LiteLLMGenerationProvider
from app.modules.generation.schemas import ChatResponse, citations_from_results
from app.modules.retrieval.schemas import SearchResult


def generate_dev_answer(
    question: str,
    results: list[SearchResult],
    retrieval_provider: str,
    degraded: bool,
) -> ChatResponse:
    """Build a grounded local answer until a configured LLM provider is available."""

    if not results:
        answer = (
            "I could not find indexed evidence for that question in this workspace. "
            "Upload and process a document, then try again."
        )
    else:
        excerpts = [result.content.strip() for result in results if result.content.strip()]
        excerpt_text = "\n\n".join(excerpts[:3])
        answer = (
            "Based on the indexed workspace sources:\n\n"
            f"{excerpt_text}\n\n"
            "This is a deterministic development response; configure an LLM provider "
            "for natural-language generation."
        )
    return ChatResponse(
        question=question,
        answer=answer,
        citations=citations_from_results(results),
        retrieval_provider=retrieval_provider,
        degraded=degraded or True,
    )


async def generate_answer(
    settings: Settings,
    question: str,
    results: list[SearchResult],
    retrieval_provider: str,
    degraded: bool,
) -> ChatResponse:
    """Use LiteLLM when configured and fall back safely when unavailable."""

    if not settings.llm_model:
        return generate_dev_answer(question, results, retrieval_provider, degraded)
    try:
        answer = await LiteLLMGenerationProvider(settings).generate(question, results)
    except Exception:
        return generate_dev_answer(question, results, retrieval_provider, True)
    return ChatResponse(
        question=question,
        answer=answer,
        citations=citations_from_results(results),
        retrieval_provider=retrieval_provider,
        degraded=degraded,
    )
