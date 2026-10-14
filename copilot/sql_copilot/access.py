"""Who is asking: a role from the semantic layer and, for a scoped role, the branches they may see.

In the prototype a principal comes from a demo persona; in production it would come from the identity
provider's claims. Either way the scope reaches SQL only through the row-level security rewrite.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class Principal(BaseModel):
    model_config = ConfigDict(frozen=True)

    user_id: str
    role: str
    branch_ids: tuple[int, ...] | None = None
    scope_label: str = ""

    @property
    def is_scoped(self) -> bool:
        return self.branch_ids is not None

    @property
    def cache_key(self) -> str:
        branches = "all" if self.branch_ids is None else ",".join(str(i) for i in sorted(self.branch_ids))
        return f"{self.role}:{branches}"
