from sqlalchemy import Column, ForeignKey, Integer, MetaData, String, Table, UniqueConstraint

from app.models import Base


def test_base_metadata_uses_naming_convention() -> None:
    assert Base.metadata.naming_convention["pk"] == "pk_%(table_name)s"


def test_constraint_names_are_deterministic() -> None:
    # Same convention on a throwaway MetaData, so Base.metadata stays empty.
    metadata = MetaData(naming_convention=Base.metadata.naming_convention)
    Table("parent", metadata, Column("id", Integer, primary_key=True))
    child = Table(
        "child",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("parent_id", ForeignKey("parent.id")),
        Column("name", String),
        UniqueConstraint("name"),
    )

    names = {c.name for c in child.constraints}

    assert names == {"pk_child", "fk_child_parent_id_parent", "uq_child_name"}
