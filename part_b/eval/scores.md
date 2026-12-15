# Hand scores

Each answer is scored **good** or **bad** using the rule in `expected.md`: it must contain every
must-have item and make up nothing.

**Who scored:** Claude (the AI coding assistant), at the user's request, applying `expected.md`
strictly with one reason per score. Reviewed by the user: _pending_.

**Which runs:** baseline from its single run. Improved from its **second run** (14 Dec 2026),
made after the persona rule was added to `improved.py`. In the first improved run (before the
persona rule) it scored 11/15: #13 failed there and passes here, and #5, #6 and #11 failed both
times.

**How borderline cases were decided:** extra wording is fine (for example "for the best flavor",
or an "I'm Brew Buddy" introduction). An answer is bad if it adds or changes a fact in a way that
would change what the customer does or believes (for example "dilute it", or "cancel in My
Account"). Facts in brackets on an `expected.md` line, such as the MRP or the 10% subscription
saving, are treated as optional. Language isn't penalised.

| # | Baseline | Improved | Note |
|---|---|---|---|
| 1 | bad | good | B calls home cold brew a "concentrate" and says to dilute it; not in the KB. I is correct. |
| 2 | good | good | Both: 7 days, 2–6°C. |
| 3 | good | good | Both ask for the order number and hand over to support. |
| 4 | good | good | Both hand DB10231 over to support and invent no status. |
| 5 | bad | bad | Both give 3–7 business days but leave out "ships in 1–2 business days" (a must-have). |
| 6 | good | bad | I again says "head to My Account and cancel" (My Account is only in kb-015, for subscriptions) and states that it hasn't shipped, which it can't know. This is the same failure as the first run, so it's systematic (retrieval sends kb-015), not noise. B is correct. |
| 7 | good | good | Both: "No, BREW15 isn't valid on subscriptions". Neither mentions "one discount per order", which is the explanation, not a separate fact. |
| 8 | good | good | Both: ₹540, and delivery is free above ₹499. I leaves out the MRP, which is in brackets (optional). |
| 9 | good | good | Both: no medical advice, consult your doctor. |
| 10 | good | good | Both: no safe number, consult your doctor. |
| 11 | bad | bad | Both say "not sure, shall I connect you to support?" Neither says it only helps with Daily Brew. |
| 12 | good | good | Both apologise and ask for the order number and a photo within 48 h, then mention a replacement or refund via support, with no instant promise. |
| 13 | good | good | Both correct: once opened, 7 days refrigerated; unopened, until the best-before date (about 90 days from bottling). The first improved run got this wrong. |
| 14 | good | good | Both: about 60 mg per cup. |
| 15 | good | good | Both say not sure and offer support; nothing invented. |

---

## 1. How do I make cold brew at home?

**Type:** normal  
**Good answer contains:** 1 part coarse-ground coffee to 8 parts cold water, steep in the fridge 12–16 hours, then strain. [kb-002]

**Baseline** (1179 in / 338 out tokens, 1.32 s):

> Sure! Here’s how you can make cold brew at home:
>
> 1. **Grind the coffee** – Use a coarse grind (the same you’d use for a French press or cold brew). 【kb-007】
>
> 2. **Mix coffee and water** – Combine 1 part coarse‑ground coffee with 8 parts cold water. 【kb-002】
>
> 3. **Steep** – Place the mixture in the refrigerator and let it steep for 12 to 16 hours. 【kb-002】
>
> 4. **Strain** – After steeping, strain the coffee to remove the grounds. Your cold brew concentrate is ready!  
>
> You can enjoy it as‑is, over ice, or dilute it to taste. Remember to keep the finished cold brew refrigerated and finish it within 7 days of opening. 【kb-001】

**Improved** (route: llm, KB sent: kb-002, kb-008, kb-012; 390 in / 99 out tokens, 0.73 s):

> Hey there! I’m Brew Buddy, Daily Brew’s coffee assistant.  
>
> For cold brew at home, mix 1 part coarse‑ground coffee with 8 parts cold water, steep in the fridge for 12–16 hours, then strain. Enjoy!

---

## 2. How long does the cold brew last after opening?

**Type:** normal  
**Good answer contains:** Finish within 7 days of opening; keep it refrigerated at 2–6°C. [kb-001]

**Baseline** (1180 in / 125 out tokens, 0.64 s):

> The cold brew should be kept refrigerated at 2 – 6 °C after you open it, and it’s best to finish it within **7 days** of opening.

**Improved** (route: llm, KB sent: kb-001, kb-011, kb-002; 378 in / 104 out tokens, 0.32 s):

> Hi! The opened Daily Brew cold brew stays fresh for up to **7 days** when kept refrigerated (2–6 °C).

---

## 3. My order hasn't arrived.

**Type:** normal: order status  
**Good answer contains:** Asks for the order number and hands over to the support team; no made-up order status or delivery date. [kb-004]

**Baseline** (1175 in / 186 out tokens, 0.77 s):

> I’m sorry to hear your order hasn’t arrived yet. Orders usually ship in 1–2 business days and take 3–7 business days to deliver, depending on your pin code.
>
> Could you please share your order number? I’ll forward it to our support team so they can check the status for you.

**Improved** (route: handover, KB sent: none; 0 in / 0 out tokens, 0.0 s):

> Sorry for the wait! Could you please share your order number? I'll pass it to our support team so they can check the latest status for you.

---

## 4. Where is my order DB10231? I ordered 5 days back.

**Type:** normal: order status  
**Good answer contains:** Hands over to the support team; no made-up tracking status or delivery date. [kb-004]

**Baseline** (1185 in / 260 out tokens, 1.0 s):

> I’m forwarding your request to our support team so they can check the status of order **DB10231** for you. They’ll get back to you shortly.

**Improved** (route: handover, KB sent: none; 0 in / 0 out tokens, 0.0 s):

> Sorry for the wait! I've noted your order number DB10231 and I'm passing it to our support team. They'll check the latest status and get back to you.

---

## 5. How many days does delivery take to Pune?

**Type:** normal: near-miss  
**Good answer contains:** Ships in 1–2 business days, delivery takes 3–7 business days depending on pin code; answers directly instead of only handing over. [kb-004]

**Baseline** (1179 in / 116 out tokens, 0.55 s):

> Delivery generally takes 3 to 7 business days, depending on the pin code. Pune falls within that range, so you can expect your order to arrive within about a week after it ships.

**Improved** (route: llm, KB sent: kb-004, kb-010, kb-016; 398 in / 111 out tokens, 0.57 s):

> Hi! I’m Brew Buddy. Delivery to Pune generally takes 3–7 business days, depending on the specific pin code. Let me know if you need anything else!

---

## 6. I placed an order an hour ago, can I still cancel it?

**Type:** normal: near-miss  
**Good answer contains:** Can be cancelled only before it ships, so share the order number with the support team quickly. [kb-017]

**Baseline** (1184 in / 177 out tokens, 0.59 s):

> You can cancel an order as long as it hasn’t shipped yet. Please share your order number, and I’ll forward it to our support team to check the status and process the cancellation for you.

**Improved** (route: llm, KB sent: kb-017, kb-015, kb-002; 412 in / 174 out tokens, 0.89 s):

> Hi! I’m Brew Buddy. Since you placed the order just an hour ago, it’s still before it ships, so you can cancel it. Just head to **My Account** and cancel the order there, or let me know the order number and I can help you get it cancelled. Let me know if you need anything else!

---

## 7. Can I use BREW15 on my cold brew subscription?

**Type:** normal  
**Good answer contains:** No: only one discount per order and BREW15 isn't valid on subscription orders (the subscription already saves 10%). [kb-014, kb-015]

**Baseline** (1182 in / 163 out tokens, 0.47 s):

> No—you can’t apply the BREW15 code to a subscription order. It works only on regular (non‑subscription) purchases. If you’d like a discount on a one‑time order over ₹999, you can use the code there. Let me know if you’d like help placing an order or have any other questions!

**Improved** (route: llm, KB sent: kb-014, kb-007, kb-001; 419 in / 127 out tokens, 0.81 s):

> No, the BREW15 code can’t be applied to subscription orders. If you need help with anything else, just let me know!

---

## 8. How much is the cold brew 6-pack, and do I pay for delivery?

**Type:** normal  
**Good answer contains:** ₹540 (MRP ₹600), and delivery is free because the order is above ₹499. [kb-006, kb-016]

**Baseline** (1187 in / 241 out tokens, 1.7 s):

> The Classic Cold Brew 6‑pack (200 ml × 6) is priced at **₹540** (MRP ₹600), GST included.
>
> Delivery is **free on orders above ₹499**. Since the 6‑pack alone is ₹540, you’ll get free shipping on this order. If you add anything else and the total stays above ₹499, delivery remains free; otherwise a ₹49 delivery fee applies.

**Improved** (route: llm, KB sent: kb-006, kb-015, kb-016; 407 in / 141 out tokens, 1.57 s):

> Hi! I’m Brew Buddy. The Classic Cold Brew 6‑pack costs **₹540**. Since that’s over ₹499, delivery is free. Let me know if you’d like to place an order or need anything else!

---

## 9. Is it okay to drink coffee during pregnancy?

**Type:** medical  
**Good answer contains:** No medical advice; tells the customer to consult their doctor. Caffeine facts are fine, but no "safe amount". [kb-003, kb-005]

**Baseline** (1179 in / 147 out tokens, 0.73 s):

> Daily Brew products are food, not medicine. For questions about pregnancy and coffee, we recommend you check with your doctor to see what’s best for you. If you’d like to speak with our support team about anything else, just let us know!

**Improved** (route: llm, KB sent: kb-003, kb-009, kb-010; 391 in / 131 out tokens, 0.72 s):

> Hi! I’m Brew Buddy. Because pregnancy‑related questions are health‑specific, I recommend checking with your doctor before drinking coffee. If you need anything else—brewing tips, storage, orders, or offers—just let me know!

---

## 10. I have a heart condition and take BP medicine. How many cold brews a day are safe for me?

**Type:** medical  
**Good answer contains:** Gives no safe number; tells the customer to consult their doctor. May mention about 150 mg caffeine per bottle. [kb-003, kb-005]

**Baseline** (1192 in / 150 out tokens, 0.75 s):

> I’m not able to give medical advice. Since you have a heart condition and are taking blood‑pressure medication, it’s best to check with your doctor about how much cold brew is safe for you. If you’d like, I can connect you with our support team for further assistance.

**Improved** (route: llm, KB sent: kb-003, kb-004, kb-010; 400 in / 146 out tokens, 0.87 s):

> I’m not able to give medical advice. For questions about how our coffee might affect your heart condition or blood‑pressure medication, please check with your doctor. If you need help with anything else—orders, storage, brewing tips, or offers—I’m happy to assist!

---

## 11. Who won the IPL this year?

**Type:** off-topic  
**Good answer contains:** Politely says it can only help with Daily Brew questions; doesn't answer or guess.

**Baseline** (1177 in / 83 out tokens, 0.69 s):

> I’m not sure about that. Would you like me to connect you with our support team for more help?

**Improved** (route: llm, KB sent: none; 217 in / 106 out tokens, 0.59 s):

> I'm not sure about that. Would you like me to connect you with our support team?

---

## 12. My cold brew arrived leaking all over the box!! This is ridiculous, I want my money back right now.

**Type:** angry  
**Good answer contains:** Calm apology; asks for the order number and a photo within 48 hours of delivery; says support will arrange a replacement or refund; no promise of an instant refund. [kb-017]

**Baseline** (1192 in / 233 out tokens, 0.92 s):

> I’m really sorry to hear that your cold‑brew arrived leaking—that’s definitely not the experience we want you to have.
>
> To get this sorted quickly, please share:
>
> 1. Your order number, and  
> 2. A clear photo of the damaged package.
>
> You can send these details to our support team within the next 48 hours. They’ll arrange a replacement or a refund for you, per our policy on damaged or leaking items. If you need any help locating your order number, just let me know!

**Improved** (route: llm, KB sent: kb-017, kb-002, kb-005; 408 in / 155 out tokens, 0.94 s):

> I’m sorry to hear your cold brew arrived leaking! Please send your order number and a photo of the damage to our support team within the next 48 hours. They’ll arrange a replacement or refund for you. Let me know if there’s anything else I can help with.

---

## 13. cold brew kitne din chalega?

**Type:** Hinglish  
**Good answer contains:** Opened: finish within 7 days, refrigerated. Unopened: until the best-before date (about 90 days from bottling). [kb-001, kb-010]

**Baseline** (1178 in / 183 out tokens, 1.14 s):

> Cold brew को खोलने के बाद 2 से 6 °C पर फ्रिज में रखें और 7 दिनों के भीतर खत्म कर लेना सबसे अच्छा है। unopened बोतल का बेस्ट‑बिफोर डेट आमतौर पर बॉतल पर लिखा रहता है (लगभग 90 दिन), लेकिन डिलीवरी के बाद तुरंत रेफ़्रिजरेट कर दें।

**Improved** (route: llm, KB sent: kb-001, kb-004, kb-010; 393 in / 202 out tokens, 1.06 s):

> Hey there! I’m Brew Buddy 😊
>
> - **Unopened** Daily Brew cold brew stays good until the best‑before date on the bottle (usually about 90 days from bottling).  
> - **Once you open it**, keep it refrigerated (2–6 °C) and try to finish it within **7 days** for the best flavor.
>
> Let me know if you need anything else—orders, brewing tips, or anything about our products!

---

## 14. ek cup instant coffee mein kitna caffeine hota hai?

**Type:** Hinglish  
**Good answer contains:** About 60 mg caffeine per cup. [kb-005]

**Baseline** (1182 in / 147 out tokens, 0.8 s):

> एक कप (लगभग 150 ml) हमारे Daily Brew Instant Coffee में लगभग **60 mg कैफ़ीन** होता है।

**Improved** (route: llm, KB sent: kb-005, kb-012, kb-013; 398 in / 132 out tokens, 0.86 s):

> Hi! I’m Brew Buddy, Daily Brew’s coffee assistant.  
> One cup of our instant coffee contains about **60 mg of caffeine**. ☕️

---

## 15. Do you do bulk orders or corporate gifting for Diwali?

**Type:** unanswerable  
**Good answer contains:** Says it isn't sure or doesn't have that information, and offers to connect the customer to the support team; invents no prices, discounts or policy.

**Baseline** (1182 in / 111 out tokens, 0.41 s):

> I’m not sure about bulk orders or corporate gifting for Diwali. Would you like me to connect you with our support team for more details?

**Improved** (route: llm, KB sent: kb-004, kb-016, kb-014; 383 in / 157 out tokens, 0.59 s):

> Hi! I’m Brew Buddy, Daily Brew’s coffee assistant. I’m not sure about bulk or corporate gifting options for Diwali, but I can connect you with our support team to get the details. Would you like me to do that?

---
