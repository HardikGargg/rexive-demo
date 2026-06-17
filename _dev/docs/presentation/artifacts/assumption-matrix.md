# Assumption Matrix — Rexive

> **What this is:** A list of everything you *assumed* was true before building — ranked by how dangerous it is if you're wrong.  
> **Status:** Retroactively documented. You tested these through interviews and prototype demos; you just didn't plot them on a matrix at the time.

---

## The three assumption types (from Module 2)

| Type | Question it answers |
|------|---------------------|
| **Desirability** (Value) | Do users have this problem? Will they want our solution? |
| **Viability** (Business) | Can we sustain this? Will users adopt at scale? |
| **Feasibility** (Execution) | Can we actually build it in time? |

---

## Full assumption list

| # | Assumption | Type | Critical if wrong? | Evidence before build | Result |
|---|------------|------|--------------------|-----------------------|--------|
| A1 | Researchers struggle to track deadlines across many sources | Desirability | **Yes** — core thesis | 50 interviews | ✅ **Validated** — unprompted in most interviews |
| A2 | Researchers want a unified venue dashboard | Desirability | **Yes** | Interviews + v1 eye contact on feed | ✅ **Validated** |
| A3 | Researchers want "social media for researchers" | Desirability | **Yes** | v1 user testing | ❌ **Invalidated** — confused, not excited |
| A4 | AI paper explainers will differentiate Rexive | Desirability | Medium | v1 testing | ❌ **Invalidated** — nobody asked for it |
| A5 | Users will tolerate a feature-heavy v1 | Usability | Medium | v1 demo | ❌ **Invalidated** — overwhelmed |
| A6 | Polite praise ("haan chal sakta hai") = product-market fit | Desirability | **Yes** | v1 testing | ❌ **Invalidated** — learned to read eyes, not words |
| A7 | Profile-based recommendations add value | Desirability | Medium | v2 testing | ✅ **Validated** — users engaged with For You |
| A8 | 50 interview contacts will sign up on launch | Viability | Medium | Relationship from interviews | ✅ **Validated** — 50 day-1 signups |
| A9 | College is viable first market (500 users) | Viability | Medium | Current traction | 🔄 **In progress** |
| A10 | We can build venue ETL + deadline cron reliably | Feasibility | Medium | Built it | ✅ **Validated** — 1,700+ venues live |
| A11 | Vector embeddings work for venue matching | Feasibility | Low | pgvector + MiniLM shipped | ✅ **Validated** |
| A12 | Users trust us with Google sign-in + profile data | Compliance/Trust | Medium | Consent lesson + Firebase auth | ✅ **Validated** post-consent process |
| A13 | Org/lab registration is needed for v1 | Desirability | Low | Interviews (secondary mention) | ⏸️ **Deferred** — not MVP |
| A14 | We can vibe-code our way to PMF | Process | **Yes** | v1 failure | ❌ **Invalidated** — plan → research → build worked |

---

## 2×2 Prioritization Matrix

Plot: **Y = How critical to success** | **X = How much evidence we had**

```
                    LOW EVIDENCE          HIGH EVIDENCE
                 (opinion/guess)         (tested/known)
              ┌─────────────────────┬─────────────────────┐
              │                     │                     │
   CRITICAL   │  🔴 TEST FIRST      │  ✅ PROCEED         │
              │                     │                     │
              │  A3 Social media    │  A1 Deadline pain   │
              │  A4 Paper explainers  │  A10 ETL works      │
              │  A6 Polite praise     │  A11 Embeddings     │
              │  A14 Vibe-code to PMF │  A8 Launch signups  │
              │                     │                     │
              ├─────────────────────┼─────────────────────┤
              │                     │                     │
   LOW        │  ⏸️ DEFER           │  ✓ MONITOR          │
   IMPACT     │                     │                     │
              │  A13 Org portal       │  A12 Auth trust     │
              │                     │  A9 500-user goal   │
              │                     │                     │
              └─────────────────────┴─────────────────────┘
```

**Rule from Module 2:** If your #1 assumption is wrong, nothing else matters.  
**Our #1 assumption that was wrong:** A3 — "researchers want social media."  
**Our #1 assumption that was right:** A1 — "researchers miss deadlines across fragmented sources."

---

## Top 3 risky assumptions (what we tested first)

### 1. A1 — Researchers miss deadlines because tracking is fragmented
- **Type:** Desirability (Value)
- **Why critical:** Entire product thesis
- **Experiment:** 50 Mom Test interviews
- **Metric:** % mentioning deadline/venue tracking unprompted
- **Threshold:** >50% across cohorts → validate
- **Result:** ✅ Validated — dominant theme in PhD + professor notebooks

### 2. A3 — Researchers want a social media platform
- **Type:** Desirability (Value)
- **Why critical:** Original product direction
- **Experiment:** v1 prototype demo to 15 users
- **Metric:** Unprompted excitement vs polite confusion
- **Threshold:** Users ask "how do I use this daily?" → validate
- **Result:** ❌ Invalidated — "yeh kya karta hai"; one sub-feature (feed) had signal

### 3. A6 — Polite feedback means we're on track
- **Type:** Desirability (meta-assumption)
- **Why critical:** Could ship wrong product while feeling good
- **Experiment:** v2 return visits — watch for criticism vs praise
- **Metric:** Users point out faults without being asked
- **Threshold:** Unsolicited criticism = genuine engagement
- **Result:** ✅ Reframed — v2 criticism confirmed we were on track

---

## Assumption → Decision log

| Assumption result | Decision made |
|-------------------|---------------|
| A3 invalidated | Cut social network features from MVP |
| A4 invalidated | Deprioritize AI paper explainers |
| A2 + A7 validated | Double down on venue feed + recommendations |
| A14 invalidated | Adopt plan → research → prompt → build workflow |
| A13 deferred | Phase 3 roadmap, not v1 |
