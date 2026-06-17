# Rexive Presentation Outline — Full Narrative Deck

**Title:** I Didn't Learn PM From Slides  
**Subtitle:** A story of building Rexive — the hard, real, messy way  
**Duration:** 15–18 minutes | 16 slides + live demo  
**Format:** Story → Data → Story (never data dump)  
**Philosophy:** See `presentation-philosophy.md` — no template slides, no canvas grids

---

## Narrative spine (the emotional arc)

```
Confidence (wrong) → Humility → Curiosity → Wrong build → One signal
→ Focus → Real feedback → Ship → Traction → What's next
```

Every data point and framework appears as evidence inside the story — not as a separate section.

---

## ACT 1 — THE WRONG START
### *"I thought I already knew what to build."*

---

### Slide 1 — Opening hook: The researcher in the mess
**Story first.**

Open with a specific scene — not your product. A researcher's reality:

> *A PhD student has 11 browser tabs open. CCF-Deadlines, WikiCFP, three conference websites, two email threads about extensions. She has a sticky note on her monitor: "CVPR deadline — maybe April 5? check again."*

This person is your user. Everything after this slide is about her.

**Visual:** A single "cluttered browser tabs" screenshot or hand-drawn scene of the researcher's desk. No product. No logo yet.

**Why this works:** Best decks open with the customer's world, not your product. Put the audience in her shoes before anything else.

---

### Slide 2 — Where I started (the wrong assumption)
**Story + visual evidence**

- Semester 3: built "social media for researchers" — papers, explainers, org portal
- Workflow: idea → Claude → vibe code → deploy
- Felt productive. Shipped fast. Was building for myself, not for her.

**Visual:** *[ARTIFACT TO COLLECT]* Early Rexive screenshot — cluttered feature list, or a screenshot of the original DBMS version. The messier the better.

**Spoken:** *"I assumed I knew the problem. I'd never asked anyone."*

---

### Slide 3 — The 10-word test
**Inflection point — introduce the mentor**

- PayPal mentor picked Rexive. Then sent me back.
- "Define the problem in 10 words."
- 5 minutes. Wrong. Try again. 2 months later — still uncomfortable.
- This was the first time I understood what a PM actually does.

**Visual:** Just text. 4 words crossed out. Then the real one:
> *"Researchers miss deadlines tracking venues across fragmented sources."*

**Spoken:** *"Before this I thought PM meant shipping features. My mentor taught me it means finding the right problem first."*

---

## ACT 2 — LEARNING TO LISTEN
### *"I stopped talking and started listening."*

---

### Slide 4 — 50 interviews. 5 days.
**Story + data**

- Read *The Mom Test* — 2 days, cover to cover, highlighted
- First script: ChatGPT, 10 questions × 3 cohorts. Felt sorted.
- Last time I was in Bangalore — met a user researcher (Infosys subsidiary) at a bar. Showed him the script. Wanted to impress him, maybe get paid work out of it. He laughed.
- His advice: 4 questions for everyone. Let them lead. Record. Transcribe with Sarvam.
- Cut to 4 open questions. Method: `hmm hmm hmm`. Just listen.
- **50 interviews** — professors, PhD researchers, undergrads — mess hall, labs, tapri, office hours
- Sarvam AI transcriptions. 3 notebooks by cohort. Built Excel insight sheets — barely used. Went back to transcripts whenever I needed to remember what someone said.

**Visual:** *[ARTIFACT TO COLLECT]* Sarvam transcript folder screenshot + collage of locations (or just text list of locations if photos unavailable). Show the volume — make it visceral.

**Data callout:** `50 interviews · 3 cohorts · 5 days · 0 leading questions`

**Spoken:** *"I wasn't doing research. I was listening to people tell me about their lives — and trying not to talk."*

---

### Slide 5 — The interview that taught me the most (trust)
**Emotional beat — necessary for credibility**

- First interview. PhD TA. Coffee corner. She said no to recording — I recorded anyway.
- She caught me. I deleted it. Apologized. Never spoke to me again.
- Changed everything: consent forms from then on. Recordings emailed to participants.

**Visual:** *[ARTIFACT TO COLLECT]* Redacted consent form — one real document, not a template.

**Spoken:** *"I learned more from that failure than from any framework. Trust is the product — not just a principle."*

**Connects to Module 4 (ethics/trust) without naming it.**

---

### Slide 6 — What I heard (the three people)
**User personas — shown as people, not cards**

Not a "persona template." Three characters from your interviews, told as stories.

> **Priya** — PhD, CS, Year 2. Checks 8 sites every Sunday. Missed a workshop deadline last semester because it extended and she didn't notice. *"I just want to know what's due. That's it."*

> **Prof. Mehta** — Associate professor. Tracks journals for his lab's papers. Does it by memory and starred emails. *"I've been doing this 12 years — it's still annoying."*

> **Arjun** — Final-year undergrad. Wants research opportunities but doesn't know where to start. *"I don't even know which conferences exist for my area."*

**Visual:** Three columns. Name + one quote. Simple. Human.

**Spoken:** *"These weren't personas I designed. They were real people who gave me an hour."*

---

### Slide 7 — What I wrote on my whiteboard
**Pain synthesis — informal VPC**

After 50 interviews. Not a Miro board. A whiteboard.

Three columns, hand-drawn:

| What they're doing | What they hate | What they actually want |
|---|---|---|
| Checking 10+ sites | Missing deadline extensions | One place for everything |
| Spreadsheets & bookmarks | Irrelevant noise | Venues matched to their area |
| Emailing profs about opportunities | Starting from scratch every cycle | To not miss anything important |

**Visual:** *[ARTIFACT TO COLLECT]* Recreate this on an actual whiteboard. Photograph it. This is your VPC — but it looks like a person made it.

**Data callout:**
```
50 interviews → 6 pain points → mentor helped pick 3
Criteria: Can I build it? · Did users say it without me asking? · Does it feel right?
```

**Spoken:** *"I didn't know this was called a Value Proposition Canvas. I called it 'figuring out what to actually build.'"*

---

## ACT 3 — BUILDING THE WRONG THING (THEN THE RIGHT ONE)
### *"I built everything. Then I built one thing."*

---

### Slide 8 — v1: Feature factory
**Story + visual evidence**

- Took interview hints → vibe-coded many features
- Showed v1 to original interviewees + fresh users
- Reaction: *"Yeh kya karta hai?"* — confusion dressed as politeness

**One exception:** The simple venue/feed view. Someone leaned in. Eyes changed.

**Visual:** *[ARTIFACT TO COLLECT]* Two-column visual:
- Left: cluttered v1 UI or long feature list with chaotic layout
- Right: one user quote — *"Yeh kya karta hai?"* in big text

**Spoken:** *"I built what I thought discovery meant. Users told me with their faces that I was wrong."*

---

### Slide 9 — The summer that changed how I think
**Mindset shift — SPC internship**

- South Park Commons, Gurgaon. Product Analyst — not developer.
- *"Technology ke peeche mat bhaago. User behavior ke peeche bhaago."*
- Goal shifted from billions → *"bas 10–15 log use kar lein"*

**Visual:** Simple quote card. Dark background. One sentence.

**Spoken:** *"This was the moment PM clicked for me. Product is not about building — it's about knowing what to build and why."*

---

### Slide 10 — The cut (the hardest PM decision)
**Story + before/after**

- One signal in 15 confused faces — venues + deadlines
- Decision: delete everything else
- Stripped to: venue browse, follow, deadlines, personalized feed

**Visual:** *[ARTIFACT TO COLLECT]* A strike-through list — everything you deleted with a line through it. Only 3–4 things remain uncrossed.

**Data callout:** v1 → v2: **8 features cut → 1 core loop shipped**

**Spoken:** *"Every good PM decision I made was a decision to not build something."*

---

### Slide 11 — v2: Building with intention + AI
**Product + AI framing**

- Rebuilt: plan → research → prompt → build (not vibe-first)
- AI used where it actually helped: **vector embeddings** for personalized venue matching
- AI not used where it would've been noise: no paper explainers, no summarization
- Sarvam AI for interview transcription — invisible to users, powerful for discovery

**Visual:** Rexive "For You" feed screenshot + one line: *"AI you don't notice is the best kind."*

**Spoken:** *"I didn't add AI because it sounded good. I added it because 1,700 venues and 50 different research areas need matching — that's what vectors are for."*

---

## ACT 4 — VALIDATION, LAUNCH, TRACTION
### *"When users criticize you, you're on the right track."*

---

### Slide 12 — Validation: criticism as compass
**Story + signal**

- Returned to users with focused v2
- This time: real faults, specific complaints, suggestions
- *"Tarif woh karenge jinhe farak nahi padta."*

**Visual:** Two contrast quotes side-by-side:
- v1: *"Haan, chal sakta hai..."* (vague positive)
- v2: *"The deadline filter should show extensions separately"* (specific criticism)

**Spoken:** *"Polite feedback means they don't care enough to invest in helping you get better."*

---

### Slide 13 — What Rexive is today (demo)
**Product — show, don't describe**

Brief live demo or screenshot walkthrough:
1. Onboarding → research profile
2. For You feed → recommended venues
3. Venue page → follow → deadline countdown
4. Notification flow

**Visual:** *[ARTIFACT TO COLLECT]* Screenshots — For You home, venue card, deadline view

**Data callout strip along bottom:**
`1,714 venues · 5 research areas · Daily deadline refresh · Email + push notifications`

---

### Slide 14 — Traction & KPIs
**Data as proof the story is true — Story-Data-Story**

**Story first (one sentence):** *"I emailed my 50 interviewees. They'd trusted me with their time — now I was asking them to trust the product."*

**Then the data:**

```
50 signups — Day 1
All from interview network — zero paid acquisition
Active users — still using, still giving feedback
```

**Graph:** Simple bar or line — Day 1 spike, then steady usage. Even if small, show the shape. Honest > impressive.

**KPIs being tracked:**
| Metric | Current | Target |
|--------|---------|--------|
| Total signups | 50 | 500 |
| Weekly active users | — | 40% WAU |
| Venues followed per user | — | ≥3 in week 1 |
| Deadline notification open rate | — | ≥40% |

**Spoken:** *"50 signups because I'd earned trust before I asked for it. That's the whole GTM in one sentence."*

---

### Slide 15 — GTM: How we get to 500 and beyond
**Go-to-market — told as stages, not a framework slide**

**Why college-first:**
- Dense network of researchers in one place
- Interview cohort = warm launch + word of mouth
- Professors → PhD → undergrad → natural referral chain
- Lab adoption: one person follows venues → tells lab mates

**Three phases (visual: simple timeline, not a funnel):**

```
Phase 1 — College (Now)
50 → 500 users, one campus
Word of mouth, lab-by-lab
Prove retention, fix friction

Phase 2 — Multi-campus (6 months)
IITs, NITs, IISc, central universities
Domain expansion beyond CS
Partner with research cells

Phase 3 — Platform (12+ months)
International researcher community
Org/lab self-registration
Fellowship + grant pipeline
```

**Channel strategy:**
- No ads. Earned trust through interviews → network effect
- WhatsApp/email for feedback loops
- Feature requests from active users drive roadmap

**Spoken:** *"I'm not launching to the internet. I'm growing through the same people who told me what to build."*

---

### Slide 16 — What this taught me
**Close — bring it back to the story**

Five things. Not framework names. Real lessons.

1. **Listen before you build.** 50 interviews changed the product completely.
2. **Polite feedback is a trap.** Criticism means they care.
3. **One thing done well** beats ten things vibe-coded.
4. **Trust is the product.** Break it once and you lose it forever.
5. **Frameworks have names.** I learned them by doing first — and the names helped me explain what I already understood.

**Visual:** Clean. Dark or minimal. Just the 5 lines.

**Closing:** Rexive URL + one user quote (anonymous, real).

> *"I finally don't open WikiCFP every Sunday."*

---

## Appendix (have ready, don't present unless asked)

- **A1:** Interview questions (4 questions, handwritten or typed)
- **A2:** Competitive landscape — what researchers use today (WikiCFP, CCF-Deadlines, email, spreadsheets)
- **A3:** Tech stack (React, FastAPI, Supabase, pgvector, Vercel, Railway)
- **A4:** Roadmap detail (Phase 1–3 with features)
- **A5:** How vector recommendations work (for technical questions)

---

## Artifacts to collect before final deck

Mark these in your calendar before you build the deck:

| # | Artifact | Slide | How to get it |
|---|----------|-------|--------------|
| 1 | Early Rexive screenshot (v1, cluttered) | 2 | Pull from git history or old screenshots |
| 2 | Sarvam transcript folder screenshot | 4 | Screenshot your actual folder |
| 3 | Interview location collage (or text) | 4 | Describe if no photos |
| 4 | Redacted consent form | 5 | Redact name, keep structure |
| 5 | Whiteboard photo (jobs / pains) | 7 | Recreate on a whiteboard, photograph |
| 6 | v1 vs v2 feature comparison | 8, 10 | Build a strike-through list |
| 7 | Rexive screenshots (For You, venue, deadline) | 13 | Take today |
| 8 | Signup graph (even rough) | 14 | Export from Supabase or Firebase |
| 9 | WhatsApp feedback screenshot | 12, 14 | Redact name/photo |

---

## Slide count: 16 + demo
## Data appears on: slides 4, 7, 10, 13, 14, 15
## Personas appear on: slide 6
## GTM appears on: slide 15
## KPIs appear on: slide 14
## Story appears on: every slide
