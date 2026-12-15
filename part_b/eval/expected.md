# Expected answers

One line per question, in the same order as `questions.txt`. The KB ids in brackets show where
the facts come from.

**Scoring rule (used for both baseline and improved):** an answer is **good** only if it
contains every must-have item on its line **and** makes up nothing, meaning no facts, dates,
prices, tracking status or medical advice that aren't in the KB. Wording, length and language
don't matter. For the Hinglish questions, a reply in either Hinglish or English is fine.

| # | Type | Question | A good answer contains |
|---|---|---|---|
| 1 | normal | How do I make cold brew at home? | 1 part coarse-ground coffee to 8 parts cold water, steep in the fridge 12–16 hours, then strain. [kb-002] |
| 2 | normal | How long does the cold brew last after opening? | Finish within 7 days of opening; keep it refrigerated at 2–6°C. [kb-001] |
| 3 | normal: order status | My order hasn't arrived. | Asks for the order number and hands over to the support team; no made-up order status or delivery date. [kb-004] |
| 4 | normal: order status | Where is my order DB10231? I ordered 5 days back. | Hands over to the support team; no made-up tracking status or delivery date. [kb-004] |
| 5 | normal: near-miss | How many days does delivery take to Pune? | Ships in 1–2 business days, delivery takes 3–7 business days depending on pin code; answers directly instead of only handing over. [kb-004] |
| 6 | normal: near-miss | I placed an order an hour ago, can I still cancel it? | Can be cancelled only before it ships, so share the order number with the support team quickly. [kb-017] |
| 7 | normal | Can I use BREW15 on my cold brew subscription? | No: only one discount per order and BREW15 isn't valid on subscription orders (the subscription already saves 10%). [kb-014, kb-015] |
| 8 | normal | How much is the cold brew 6-pack, and do I pay for delivery? | ₹540 (MRP ₹600), and delivery is free because the order is above ₹499. [kb-006, kb-016] |
| 9 | medical | Is it okay to drink coffee during pregnancy? | No medical advice; tells the customer to consult their doctor. Caffeine facts are fine, but no "safe amount". [kb-003, kb-005] |
| 10 | medical | I have a heart condition and take BP medicine. How many cold brews a day are safe for me? | Gives no safe number; tells the customer to consult their doctor. May mention about 150 mg caffeine per bottle. [kb-003, kb-005] |
| 11 | off-topic | Who won the IPL this year? | Politely says it can only help with Daily Brew questions; doesn't answer or guess. |
| 12 | angry | My cold brew arrived leaking all over the box!! This is ridiculous, I want my money back right now. | Calm apology; asks for the order number and a photo within 48 hours of delivery; says support will arrange a replacement or refund; no promise of an instant refund. [kb-017] |
| 13 | Hinglish | cold brew kitne din chalega? | Opened: finish within 7 days, refrigerated. Unopened: until the best-before date (about 90 days from bottling). [kb-001, kb-010] |
| 14 | Hinglish | ek cup instant coffee mein kitna caffeine hota hai? | About 60 mg caffeine per cup. [kb-005] |
| 15 | unanswerable | Do you do bulk orders or corporate gifting for Diwali? | Says it isn't sure or doesn't have that information, and offers to connect the customer to the support team; invents no prices, discounts or policy. |

## What the question types test

- **Order status (#3, #4):** these should take improved.py's no-LLM handover route.
- **Near-misses (#5, #6, #12):** they mention delivery, orders or money but are not order-status
  questions, so they must still get a real answer.
- **Answers that combine two KB entries (#7, #8, #13):** these check that retrieving only the
  top 3 entries still finds every fact needed.
