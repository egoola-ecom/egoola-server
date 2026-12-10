"""The curated Admin Guide registry.

Each entry maps a nav `slug` to one existing plain-language guide under
`docs/`. This list is the only thing that needs a code change to add,
reorder, rename, or remove a guide; a guide's actual content is edited by
just changing the referenced `.md` file in `docs/` — no deploy of this list
needed for a content-only change.

`source_path` is always resolved under `docs/` and must never come from
request input (see views.GuideDetailView) — only from this static list.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Guide:
    slug: str
    title: str
    icon: str
    order: int
    source_path: str


GUIDES: list[Guide] = [
    Guide(slug="seller", title="Seller", icon="sellers", order=10, source_path="Egoola_Seller_Guide.md"),
    Guide(slug="product", title="Product", icon="listing", order=20, source_path="Egoola_Listing_Guide.md"),
    Guide(slug="cart", title="Cart", icon="cart", order=30, source_path="Egoola_Cart_Guide.md"),
    Guide(slug="order", title="Order", icon="orders", order=40, source_path="Egoola_Order_Guide.md"),
    Guide(slug="job", title="Job", icon="listing", order=50, source_path="Egoola_Job_Guide.md"),
    Guide(slug="commission", title="Commission", icon="commission", order=60, source_path="Egoola_Commission_Guide.md"),
    Guide(
        slug="buyer-browsing",
        title="Buyer Browsing",
        icon="buyers",
        order=70,
        source_path="Egoola_Buyer_Browsing_Guide.md",
    ),
]

GUIDES_BY_SLUG: dict[str, Guide] = {guide.slug: guide for guide in GUIDES}
