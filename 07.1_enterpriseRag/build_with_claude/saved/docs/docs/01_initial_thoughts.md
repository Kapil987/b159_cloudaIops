# Initial thoughts

Written by a human, before opening Claude. Messy is fine.

We run support for an airline called Skylark Air. Passengers and support staff ask the same questions again and again: refunds, baggage, what to do when a flight is late.

The answers exist, but they sit in long documents that nobody reads. When we tried a normal chatbot, it made up a refund rule that sounded right and was wrong. We would have to pay for that.

So we want a chat that:

- answers only from our own documents and shows which document it used
- says "I don't know" when the documents don't cover it
- understands our internal codes, like DX-471
- never shows manager-only documents to a passenger
- uses the newest version when a policy changes

Who uses it: passengers, support staff, duty managers.

What worries us: wrong answers, leaking the compensation limits, and not knowing why it said something.

```mermaid
flowchart LR
    P["Passenger"]:::u --> A["Our app"]:::a
    S["Support staff"]:::u --> A
    M["Duty manager"]:::u --> A
    D["Policy documents"]:::d --> A
    A --> R["Answer + source"]:::r
    classDef u fill:#2563EB,stroke:#1E3A8A,color:#fff
    classDef a fill:#7C3AED,stroke:#4C1D95,color:#fff
    classDef d fill:#D97706,stroke:#78350F,color:#fff
    classDef r fill:#059669,stroke:#064E3B,color:#fff
```

## Answers from the interview

1. **Who may upload documents?** Staff and managers. A manager must approve what staff upload.
2. **How do we know who someone is?** They log in. We already use Auth0.
3. **What if the documents don't have the answer?** Say so. Never guess.
4. **How will we know the app is good?** We write questions with correct answers first, then score the app against them.
