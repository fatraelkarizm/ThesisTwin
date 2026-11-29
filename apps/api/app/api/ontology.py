from fastapi import APIRouter

from app.schemas.ontology import ElementTypeOut, ImpactCheckOut, OntologyOut, RelationOut
from app.services import config

router = APIRouter()


@router.get("/ontology")
def get_ontology() -> OntologyOut:
    """Tipe elemen, label, dan relasi dari config/ontology.yaml, agar UI tidak menyalinnya."""
    ont = config.ontology()
    types = [
        ElementTypeOut(
            id=t.id, label=t.label, short=t.short or t.label, code=t.code, layer=t.layer
        )
        for t in ont.element_types
    ]
    relations = [
        RelationOut(source=r.source, target=r.target, type=r.type, granularity=r.granularity)
        for r in ont.relations
    ]
    impact = {
        src: [ImpactCheckOut(affected=c.affected, check=c.check) for c in checks]
        for src, checks in ont.impact.items()
    }
    return OntologyOut(element_types=types, relations=relations, map=ont.map, impact=impact)
