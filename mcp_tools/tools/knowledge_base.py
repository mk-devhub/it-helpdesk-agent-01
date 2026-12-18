"""Acme Corp Knowledge Base MCP Tool Implementation.

Implements structured article search and IT troubleshooting guidance.
"""

from typing import Union

from mcp_tools.schemas import (
    KnowledgeBaseArticle,
    KnowledgeBaseSearchRequest,
    KnowledgeBaseSearchResponse,
    ToolErrorResponse,
)
from mcp_tools.synthetic_db import get_db_connection


def search_knowledge_base_articles(req: KnowledgeBaseSearchRequest) -> Union[KnowledgeBaseSearchResponse, ToolErrorResponse]:
    """Search the Acme Corp IT Knowledge Base for troubleshooting articles, policies, and setup manuals.

    Args:
        req: Validated KnowledgeBaseSearchRequest with search query and optional category filter.

    Returns:
        KnowledgeBaseSearchResponse containing matching articles with step-by-step procedures,
        or ToolErrorResponse if no relevant content is indexed.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    search_wildcard = f"%{req.query.strip()}%"

    if req.category:
        cursor.execute("""
            SELECT article_id, title, category, summary, content, tags
            FROM knowledge_base
            WHERE category = ? AND (title LIKE ? OR content LIKE ? OR tags LIKE ?)
        """, (req.category, search_wildcard, search_wildcard, search_wildcard))
    else:
        cursor.execute("""
            SELECT article_id, title, category, summary, content, tags
            FROM knowledge_base
            WHERE title LIKE ? OR content LIKE ? OR tags LIKE ?
        """, (search_wildcard, search_wildcard, search_wildcard))

    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return ToolErrorResponse(
            error_code="NO_ARTICLES_FOUND",
            message=f"No knowledge base articles matched query '{req.query}'" + (f" in category '{req.category}'" if req.category else "") + ".",
            recovery_guidance="Broaden the query keywords (e.g. 'vpn', 'okta', 'wifi', 'password', 'access') or remove the category filter."
        )

    articles = [
        KnowledgeBaseArticle(
            article_id=r["article_id"],
            title=r["title"],
            category=r["category"],
            summary=r["summary"],
            content=r["content"],
            tags=[t.strip() for t in r["tags"].split(",")]
        )
        for r in rows
    ]

    return KnowledgeBaseSearchResponse(
        total_found=len(articles),
        articles=articles
    )
