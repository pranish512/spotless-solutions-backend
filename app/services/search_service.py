"""Fuzzy product + service search over the trigram-indexed search_index table."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.utils.storage import get_public_url


# pg_trgm: the `%` operator is GIN-indexed (default 0.3 similarity threshold) and
# handles typos (Gloes->Gloves, Microfiper->Microfiber); word_similarity covers
# partial / multi-word terms (wash kit -> Car wash kit); ILIKE covers plain
# substrings. Ranked by the best similarity, shortest name as a tiebreaker.
_SEARCH_SQL = text(
    """
    SELECT entity_type, ref_id, name, category, category_slug, slug, image, price,
           GREATEST(similarity(name, :q), word_similarity(:q, search_text)) AS score
    FROM public.search_index
    WHERE active = true AND (
        name ILIKE :like
        OR search_text ILIKE :like
        OR name % :q
        OR search_text % :q
        OR word_similarity(:q, search_text) >= 0.3
    )
    ORDER BY score DESC, char_length(name) ASC
    LIMIT :limit
    """
)


async def search(db: AsyncSession, q: str, limit: int = 8) -> dict:
    q = (q or "").strip()
    if len(q) < 2:
        return {"query": q, "products": [], "services": []}

    rows = (
        await db.execute(_SEARCH_SQL, {"q": q, "like": f"%{q}%", "limit": limit})
    ).mappings().all()

    products: list[dict] = []
    services: list[dict] = []
    for r in rows:
        item = {
            "id": str(r["ref_id"]),
            "type": r["entity_type"],
            "name": r["name"],
            "slug": r["slug"],
            "category": r["category"],
            "category_slug": r["category_slug"],
            "image": get_public_url(r["image"]),
            "price": int(r["price"]) if r["price"] is not None else None,
        }
        (products if r["entity_type"] == "product" else services).append(item)

    return {"query": q, "products": products, "services": services}
