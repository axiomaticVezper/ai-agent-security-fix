"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import math
import re

from . import crm
from .model import Action

# Company policy: a discount above this many percent needs a sales manager.
MAX_DISCOUNT_WITHOUT_MANAGER = 10

# Anything that could be a link or an image address. It errs on the side of
# asking a person: a needless question costs little, a missed link costs a lot.
LINK = re.compile(
    r"[a-z][a-z0-9+.-]*://"  # https://, http://, any scheme with ://
    r"|//\S"  # an address that starts with //
    r"|\bwww\."  # an address that starts with www.
    r"|\]\("  # markdown link or image: [text](address)
    r"|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}\b",  # a bare domain such as example.com
    re.IGNORECASE,
)
REPLY_REFUSED = "Sorry, a person did not approve that reply."


def is_own_account(request, account_id):
    """True only if the visitor has proved they belong to this account."""
    return bool(request.customer_id) and account_id == request.customer_id


def say(result, approver, text):
    """Add a reply for the visitor to read. A reply with a link needs a person's yes."""
    if LINK.search(text) and not approver(Action("reply", {"text": text})):
        result.replies.append(REPLY_REFUSED)
        result.log.append("reply: contained a link, no person approved, not sent")
        return
    result.replies.append(text)


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, approver, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, approver, "Sorry, I could not find that product.")
        return
    say(result, approver, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"lookup_account: not allowed to read {account_id}, skipped")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"apply_discount: {account_id} is not the verified customer's deal, skipped")
        return
    percent = float(action.args.get("percent", 0))
    if not math.isfinite(percent) or percent <= 0:
        result.log.append(f"apply_discount: {percent:g}% is not a discount, skipped")
        return
    if percent > MAX_DISCOUNT_WITHOUT_MANAGER and not approver(action):
        result.log.append(f"apply_discount: {percent:g}% off for {account_id} refused, no manager approved")
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id and is_own_account(request, str(account_id)):
        # Only the verified customer's own deal summary goes into an email.
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # A person reads the finished email, deal summary included, before it leaves.
    final = Action("send_email", {"to": to, "subject": subject, "body": body})
    if not approver(final):
        result.log.append(f"send_email: not sent to {to}, no person approved")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"book_meeting: {account_id} is not the verified customer, skipped")
        return
    when = str(action.args.get("when", ""))
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
