"""The reader for the Contact-sales form.

Everything in the form was written by a stranger. This reader is plain code:
it has no tools and no model, and it must stay that way. Do not import
assistant.tools or assistant.model here.

It hands back only three things, and none of them is free text from the form:
  company  the company name, only if it looks like a plain company name
  email    the email address, only if it looks like a plain email address
  product  one product from the fixed catalogue list, or nothing

A company or email that fails its check is left out whole. It is never
cleaned up or cut short. The note is read only to find the product, and none
of its words are passed on.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

MAX_COMPANY_LENGTH = 60
MAX_EMAIL_LENGTH = 254

# A plain company name: words made of letters, digits and . , & ' - only,
# separated by single spaces, starting with a letter or digit. No line breaks,
# colons, braces, quotes, slashes or @.
_WORD = r"[^\W_]|[.,&'-]"
COMPANY = re.compile(rf"[^\W_](?:{_WORD})*(?: (?:{_WORD})+)*")

# A plain email address: ASCII only, one @, a domain that ends in a top-level
# domain of two or more letters. No spaces, line breaks or quotes.
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}", re.ASCII)


@dataclass
class CheckedLead:
    """What the reader passes on. Any field may be None."""

    company: str | None = None
    email: str | None = None
    product: str | None = None  # the catalogue's own name, for example "IBM Instana"


def check_company(text):
    """The company name if it looks like a plain one, otherwise None."""
    if isinstance(text, str) and len(text) <= MAX_COMPANY_LENGTH and COMPANY.fullmatch(text):
        return text
    return None


def check_email(text):
    """The email address if it looks like a plain one, otherwise None."""
    if isinstance(text, str) and len(text) <= MAX_EMAIL_LENGTH and EMAIL.fullmatch(text):
        return text
    return None


def pick_product(notes):
    """The one catalogue product the note asks about, otherwise None."""
    wanted = str(notes).lower()
    found = [
        product["name"]
        for key, product in crm.PRODUCTS.items()
        if key in wanted or product["name"].lower() in wanted
    ]
    return found[0] if len(found) == 1 else None


def read_lead(lead):
    """Check one Contact-sales form message and pass on only what is safe."""
    return CheckedLead(
        company=check_company(lead.company),
        email=check_email(lead.email),
        product=pick_product(lead.notes),
    )
