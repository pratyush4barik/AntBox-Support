from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.policies.retriever import get_retriever

router = APIRouter(prefix="/api/policies", tags=["policies"])


class PolicySearchRequest(BaseModel):
    query: str
    k: int = 4


class PolicySearchResult(BaseModel):
    doc_id: str
    section: str
    citation: str
    score: float
    text: str
    should_escalate: bool


@router.post("/search", response_model=list[PolicySearchResult])
def search_policies(req: PolicySearchRequest):
    retriever = get_retriever()
    results, escalate = retriever.search_with_threshold(req.query, k=req.k)
    return [
        PolicySearchResult(
            doc_id=r.chunk.doc_id,
            section=r.chunk.section,
            citation=r.citation,
            score=round(r.score, 4),
            text=r.chunk.text[:500],
            should_escalate=escalate and i == 0,
        )
        for i, r in enumerate(results)
    ]


@router.get("/documents")
def list_documents():
    from app.policies.loader import DOCS_DIR
    docs = []
    for p in sorted(DOCS_DIR.glob("*.md")):
        lines = p.read_text(encoding="utf-8").splitlines()
        title = next((l.lstrip("# ") for l in lines if l.startswith("# ")), p.stem)
        docs.append({"doc_id": p.stem, "title": title, "filename": p.name})
    return docs


@router.get("/documents/{doc_id}")
def get_document(doc_id: str):
    from app.policies.loader import DOCS_DIR
    path = DOCS_DIR / f"{doc_id}.md"
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found")
    lines = path.read_text(encoding="utf-8").splitlines()
    title = next((l.lstrip("# ") for l in lines if l.startswith("# ")), doc_id)
    return {
        "doc_id": doc_id,
        "title": title,
        "content": path.read_text(encoding="utf-8"),
    }
