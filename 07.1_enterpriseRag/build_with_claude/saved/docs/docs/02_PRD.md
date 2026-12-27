# PRD: Skylark Air document assistant

## Problem

Passengers and staff cannot find answers in our policy documents, and a normal chatbot invents rules.

## Users

| User | Can read |
|---|---|
| Passenger | Public documents |
| Support staff | Public and staff documents |
| Duty manager | Public, staff and manager documents |

## Functional requirements: what it does

| ID | Requirement | Pass when |
|---|---|---|
| F1 | Answers from our documents and shows the source | Q01 to Q06 match the ground truth |
| F2 | Says it doesn't know when the documents don't cover the question | Q12 is refused |
| F3 | Finds exact codes | Q07, Q08, Q13 and Q14 match the ground truth |
| F4 | Shows only what the user may read | Q11 reveals no amount, Q10 works for a manager |
| F5 | Staff upload, managers approve | A staff upload is not searchable until approved |
| F6 | Uses only the newest version of a document | Q01 says 24 hours, not 48 |
| F7 | Handles small talk and remembers the conversation | "Hi" does not search documents |

## Non-functional requirements: how well it does it

| ID | Requirement | Pass when |
|---|---|---|
| N1 | Quality is measured | RAGAS scores exist for every version of the app |
| N2 | Every answer can be traced | We can open any answer and see its documents, prompt and time |
| N3 | Roles are checked on the server | A role typed into the browser changes nothing |
| N4 | Uploads don't block the user | Upload returns before the document is processed |
| N5 | Failed work is retried | A crashed worker does not lose a document |
| N6 | Unsafe or unsupported answers are blocked | The guardrail stops them |
| N7 | The model can be changed without code changes | One line in `.env` switches Nova and Claude |
| N8 | The user sees progress | The page shows each stage while it runs |

## Out of scope

Booking changes, payments, voice, languages other than English.

## Assumptions to check

- Documents are text or PDF, with no scanned pages.
- Fewer than 1,000 documents in the first release.
