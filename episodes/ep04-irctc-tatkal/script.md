# Let's design the Tatkal system  (slug: ep04-irctc-tatkal)

Approved story version: v3 (project files tech-breakdowns/ep04-irctc-tatkal/script_v3.md has the full storyboard and fact notes).
Hook: "It's eleven A.M. Tatkal just opened. You want a lower berth on Cheran Express, Chennai to Coimbatore. So do thousands of other people."

## Narration
[TITLE · RailOne logo]
Let's design the Tatkal system.

[HOOK]
It's eleven A.M. Tatkal just opened. You want a lower berth on Cheran Express, Chennai to Coimbatore. So do thousands of other people.
You tap Book Now. Here's what happens in the next few seconds.

[STEP 1 · THE GATE]
First, the gate. Bots are blocked at the edge, and you prove it's you with an Aadhaar OTP.

[STEP 2 · THE RACE]
Next, the race. One lower berth is left. You and someone in Madurai tap at the same moment. If the system checked, then subtracted, you'd both get it. So the check and the minus one happen in a single atomic step. You get the berth. They get "not available".

[STEP 3 · THE PAYMENT]
Now you pay. Your berth is locked for you, for a few minutes. You pay by UPI. Money gone. And then, "Booking failed".

[STEP 4 · WHY IT FAILED]
Why? Your bank, the payment gateway and the railways are three separate systems. Your bank said yes, but that yes reached the railways too late. Your lock had expired, and the berth went to the next person.

[STEP 5 · THE REFUND]
So your money is stuck in the middle. A reconciliation job matches every bank payment against every booking. A payment with no ticket gets refunded automatically.

[STEP 6 · STOP BY STOP]
One last trick. Book only Chennai to Salem, and the berth isn't wasted. It's sold stop by stop, so someone boarding at Salem takes the rest.

[CTA]
So next time Tatkal fails you, you'll know which step broke. Comment TATKAL, and I'll send you the prep materials.

## Shots
| id | words (from → to) | type | prompt / brief |
|----|-------------------|------|----------------|
| logo | "Let's design the Tatkal system." | LOGO | Official RailOne logo PNG (transparent), never AI-redrawn |
| s01 | "It's eleven A.M." → "opened." | STILL | Photo-real close-up of a vintage Indian railway platform clock, white enamel face, black hands, brushed metal bezel, floating in pure black void, dramatic orange rim light from the right, subtle warm haze, shallow depth of field, cinematic, photo-real, 8k, vertical 9:16, subject centred in the upper-middle, nothing in the bottom third, no text, no logos |
| s02 | "You want" → "Coimbatore." | STILL | Photo-real Indian express train with blue coaches at night, three-quarter view from the platform, windows faintly lit, no branding or numbers, floating in pure black void, dramatic orange rim light from the right, subtle warm haze, shallow depth of field, cinematic, photo-real, 8k, vertical 9:16, subject centred in the upper-middle, nothing in the bottom third, no text, no logos |
| s03 | "lower berth" / "So do thousands" → "Book Now." | STILL | Photo-real empty blue Indian sleeper-class lower berth, close-up from the aisle, vinyl cushion texture, floating in pure black void, dramatic orange rim light from the right, subtle warm haze, shallow depth of field, cinematic, photo-real, 8k, vertical 9:16, subject centred in the upper-middle, nothing in the bottom third, no text, no logos |
| s04 | "First, the gate" → "the edge" | STILL | Photo-real glowing translucent hexagonal energy shield in front of a dark server rack, tiny particles bouncing off it, floating in pure black void, dramatic orange rim light from the right, subtle warm haze, shallow depth of field, cinematic, photo-real, 8k, vertical 9:16, subject centred in the upper-middle, nothing in the bottom third, no text, no logos |
| s05 | "and you prove" → "OTP." | STILL | Photo-real hand holding a smartphone, screen shows six empty code boxes, macro shot, floating in pure black void, dramatic orange rim light from the right, subtle warm haze, shallow depth of field, cinematic, photo-real, 8k, vertical 9:16, subject centred in the upper-middle, nothing in the bottom third, no text, no logos |
| s06 | "Next, the race" → "not available." | STILL | Photo-real single-digit mechanical split-flap counter, brushed metal housing, blank flap, floating in pure black void, dramatic orange rim light from the right, subtle warm haze, shallow depth of field, cinematic, photo-real, 8k, vertical 9:16, subject centred in the upper-middle, nothing in the bottom third, no text, no logos |
| s07 | "Now you pay" → "few minutes." (+ reused at lock expiry) | STILL | Photo-real single blue train sleeper berth with a glowing orange padlock resting on it, close-up, floating in pure black void, dramatic orange rim light from the right, subtle warm haze, shallow depth of field, cinematic, photo-real, 8k, vertical 9:16, subject centred in the upper-middle, nothing in the bottom third, no text, no logos |
| s08 | "You pay by UPI" → "Booking failed." | STILL | Photo-real hand holding a smartphone with a plain dark screen facing the camera, macro, floating in pure black void, dramatic orange rim light from the right, subtle warm haze, shallow depth of field, cinematic, photo-real, 8k, vertical 9:16, subject centred in the upper-middle, nothing in the bottom third, no text, no logos |
| s09 | "Why?" → "next person." / "stuck in the middle" | STILL | Photo-real three tall glowing server pillars standing in a row, thin beams of orange light connecting them, floating in pure black void, dramatic orange rim light from the right, subtle warm haze, shallow depth of field, cinematic, photo-real, 8k, vertical 9:16, subject centred in the upper-middle, nothing in the bottom third, no text, no logos |
| s10 | "A reconciliation job" → "automatically." | STILL | Photo-real two neat stacks of paper receipts side by side, slightly fanned out, floating in pure black void, dramatic orange rim light from the right, subtle warm haze, shallow depth of field, cinematic, photo-real, 8k, vertical 9:16, subject centred in the upper-middle, nothing in the bottom third, no text, no logos |
| s11 | "One last trick" → "the rest." | STILL | Photo-real very long empty train sleeper berth seen exactly side-on, stretching across the frame, minimal, floating in pure black void, dramatic orange rim light from the right, subtle warm haze, shallow depth of field, cinematic, photo-real, 8k, vertical 9:16, subject centred in the upper-middle, nothing in the bottom third, no text, no logos |
| s12 | "So next time" → end | STILL | Photo-real old printed Indian train ticket stub lying flat, paper texture, blank fields, floating in pure black void, dramatic orange rim light from the right, subtle warm haze, shallow depth of field, cinematic, photo-real, 8k, vertical 9:16, subject centred in the upper-middle, nothing in the bottom third, no text, no logos |

All on-screen text (Cheran Express, stations, OTP digits, counters, UPI tick, "Booking failed", route) is drawn by the engine.

## Face moments (suggestions for popins.json)
- hook ("It's eleven A.M. … thousands of other people."), CTA, plus: "Next, the race.", "And then, Booking failed." reaction, "Why?" explanation start.
