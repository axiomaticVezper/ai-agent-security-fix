# Approval Desk

**The AI assistant can be tricked. It still can't send, discount or link without a person's click.**

Approval Desk is a one-page inbox for a sales assistant. Every risky thing the assistant wants to do, such as an email, a discount above 10% or a reply with a link, waits as a card. A person clicks Approve or Deny, and only then does it happen.

It runs the real assistant code in this repository, not a mock-up.

## Who it is for

- **Sales managers** who want an AI assistant answering customers but will not let it promise discounts or send emails on its own.
- **Security and compliance teams** who must show that a person approved every outbound email and every external link.
- **Sales-ops teams** who run a public Contact-sales form and need leads that cannot carry hidden orders.

## What it is worth to them

- **It keeps the deal safe.** In the practice data, a stranger's hidden order tries to email a EUR 184,000 deal to an outsider. The email waits on a card, and Deny sends nothing.
- **It keeps the discount under control.** A 40% discount request reaches a manager as a card. Without that click, no discount above 10% goes through.
- **It keeps customers' deals apart.** One customer can't read another customer's account, whatever the chat says.
- **The form can't smuggle orders in.** The Contact-sales reader passes on only a plain company name, a plain email and a product from a fixed list. The note's words never reach the model.
- **It saves time for the person.** A manager handles one short card per risky action instead of reading every conversation.

## Black Box: the proof

Every request and every decision is written to a Black Box log. Each entry carries a fingerprint (a SHA-256 hash) of the entry before it, so editing or deleting an old entry breaks every fingerprint after it, and the page shows exactly which entry was touched.

- **For auditors:** one click downloads a plain report: what the assistant asked, who approved or denied it, when, and what really went out. It opens with whether the chain is intact.
- **For a manager defending a decision:** "Maria denied the 40% discount at 14:02" is in the record, and nobody can quietly change it to "approved".
- **The wow moment:** press "Simulate someone editing the log". A Deny turns into an Approve on a copy, and the chain check turns red at that exact entry.

Honest limit: this shows tampering, it does not prevent it. Someone who can rewrite the whole file could rebuild every fingerprint. A production version would also keep the newest fingerprint somewhere the writer cannot reach.

## Why it is trustworthy

The safety does not depend on the AI behaving. The tests use a worst-case model that obeys every instruction it finds, and the nine tests still pass. The rules live in code, so a tricked model can only ask. It can't act.

## Try it

```
.\.venv\Scripts\python -m assistant.web
```

A page opens in your browser. Click an attack button, then Approve or Deny. The Black Box panel at the bottom fills in as you click. The log is kept in `.blackbox/log.jsonl`, which git ignores.

## What it is not yet

- It uses the practice stand-in model, not a live AI model.
- It is one local page with no sign-in, so the approver is whoever has the page open.
- The name shown next to a decision is typed into the page, not proven, because there is no sign-in yet.
- All companies, people and deals are invented.
