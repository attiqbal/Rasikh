"""Memberships and tenant scoping (WS0, red-team H2)."""

from uuid import uuid4

import pytest
from sqlalchemy import Uuid, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.modules.tenancy.memberships import (
    AGGREGATE_ONLY_ROLES,
    SENSITIVE_DATA_ROLES,
    Membership,
    MembershipError,
    Role,
    has_role,
    organisations_for,
)
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level


class _Base(DeclarativeBase):
    pass


class _Row(_Base):
    __tablename__ = "t_rows"
    id: Mapped[object] = mapped_column(Uuid, primary_key=True)
    organisation_id: Mapped[object] = mapped_column(Uuid)


def test_roles_only_at_their_levels() -> None:
    with pytest.raises(MembershipError):
        Membership(uuid4(), uuid4(), Role.AUTHORITY_ADMIN, Level.SCHOOL, uuid4())
    with pytest.raises(MembershipError):
        Membership(uuid4(), uuid4(), Role.PUPIL, Level.SCHOOL, uuid4())
    Membership(uuid4(), uuid4(), Role.WELFARE_TEAM, Level.SCHOOL, uuid4())


def test_authorities_never_see_sensitive_pupil_data() -> None:
    assert Role.AUTHORITY_ADMIN not in SENSITIVE_DATA_ROLES
    assert Role.AUTHORITY_ADMIN in AGGREGATE_ONLY_ROLES
    assert Role.WELFARE_TEAM in SENSITIVE_DATA_ROLES


def test_one_person_many_schools() -> None:
    me, a, b = uuid4(), uuid4(), uuid4()
    ms = [Membership(me, a, Role.TEACHER, Level.SCHOOL, a),
          Membership(me, b, Role.PARENT, Level.SCHOOL, b)]
    assert organisations_for(ms, [Role.TEACHER]) == {a}
    assert has_role(ms, b, Role.PARENT) and not has_role(ms, b, Role.TEACHER)


def test_scoped_query_filters_and_empty_matches_nothing() -> None:
    a = uuid4()
    sql = str(scoped(select(_Row), _Row.organisation_id, {a}).compile())
    assert "organisation_id IN" in sql
    empty = str(scoped(select(_Row), _Row.organisation_id, set()).compile(
        compile_kwargs={"literal_binds": True}))
    assert "false" in empty.lower() or "0 = 1" in empty
