# Experiment Backlog — Rexive

> **What this is:** A ordered list of small tests you ran (or should run) to de-risk assumptions — each with hypothesis, method, metric, and pass/fail threshold.  
> **Status:** Retroactively documented. You ran these experiments; they just weren't written in this format at the time.

---

## Template (from Module 2)

For each risky assumption:

1. **Hypothesis** — "We believe X is true"
2. **Experiment** — What will we do to test it?
3. **Metric** — How do we measure the result?
4. **Threshold** — What result validates / invalidates?
5. **Timeline** — How long?
6. **Outcome** — What happened?

---

## Phase 0 — Discovery (before building)

### EXP-01: Do researchers have deadline-tracking pain?

| Field | Detail |
|-------|--------|
| **Hypothesis** | Researchers lose track of venue deadlines because sources are fragmented |
| **Experiment** | 50 Mom Test interviews (4 open questions, 3 cohorts) |
| **Method** | User interviews — past behavior, not future intent |
| **Metric** | # of unprompted mentions of deadline/venue tracking pain |
| **Threshold** | ≥25/50 interviews mention unprompted → validate |
| **Timeline** | 5 days |
| **Outcome** | ✅ **Validated** — dominant theme; drove 6 pain points → 3 priorities |

---

### EXP-02: Can we extract reliable insights from interviews?

| Field | Detail |
|-------|--------|
| **Hypothesis** | Recorded + transcribed interviews beat live note-taking |
| **Experiment** | Sarvam AI transcription → 3 cohort notebooks |
| **Method** | Record with consent, transcribe, tag by cohort |
| **Metric** | Can we answer "what did user X say about Y?" from transcripts |
| **Threshold** | Recall specific quotes for pain point synthesis |
| **Timeline** | 1 week post-interviews |
| **Outcome** | ✅ **Validated** — used for memory-lane lookup; LLM excel sheets unused |

---

### EXP-03: Is our interview script over-engineered?

| Field | Detail |
|-------|--------|
| **Hypothesis** | 30 scripted questions produce better insights than 4 open ones |
| **Experiment** | Show script to user researcher; compare with bar conversation approach |
| **Method** | Expert review + field test |
| **Metric** | Quality of user stories vs leading answers |
| **Threshold** | Expert says simplify → pivot script |
| **Timeline** | 1 day |
| **Outcome** | ❌ **Invalidated** (script) — cut to 4 questions; "hmm hmm hmm" listening |

---

## Phase 1 — Build v1 & test (failed path)

### EXP-04: Will users want a multi-feature researcher platform?

| Field | Detail |
|-------|--------|
| **Hypothesis** | Researchers want social feed + explainers + org features in one app |
| **Experiment** | Build v1 prototype; demo to 15 original + fresh interviewees |
| **Method** | Prototype testing (coded prototype, highest fidelity) |
| **Metric** | Unprompted excitement; daily-use intent; feature comprehension |
| **Threshold** | ≥60% say they'd use weekly without prompting → validate |
| **Timeline** | 2 weeks build + 1 week testing |
| **Outcome** | ❌ **Invalidated** — polite confusion ("yeh kya karta hai"); pseudo-praise only |

---

### EXP-05: Which v1 feature creates genuine desire?

| Field | Detail |
|-------|--------|
| **Hypothesis** | At least one feature will show non-verbal positive signal |
| **Experiment** | Same v1 demos; watch eyes/body language, not just words |
| **Method** | Qualitative observation during demo |
| **Metric** | Feature that triggers lean-in, follow-up questions, or smile |
| **Threshold** | One clear signal among many weak ones |
| **Timeline** | During EXP-04 sessions |
| **Outcome** | ✅ **Partial** — venue/feed view only; everything else flat |

---

## Phase 2 — Pivot & focused MVP

### EXP-06: Will users adopt a venue-only Rexive?

| Field | Detail |
|-------|--------|
| **Hypothesis** | Stripping to venue tracking + feed solves the validated pain |
| **Experiment** | Rebuild MVP (venues, follow, deadlines, For You feed); give to 10 users |
| **Method** | Coded prototype — let them use it, don't demo |
| **Metric** | Unsolicited criticism + return usage |
| **Threshold** | Users point out faults AND come back → validate |
| **Timeline** | 3 weeks build + 2 weeks testing |
| **Outcome** | ✅ **Validated** — real criticism = engagement signal |

---

### EXP-07: Do profile-based recommendations help discovery?

| Field | Detail |
|-------|--------|
| **Hypothesis** | Vector recommendations surface venues users didn't know about |
| **Experiment** | Ship For You feed with embedding-based matching |
| **Method** | Observe follow actions from recommended vs browsed venues |
| **Metric** | % of follows originating from For You vs manual browse |
| **Threshold** | ≥30% of new follows from recommendations → validate |
| **Timeline** | Post-v2 launch (analytics pending) |
| **Outcome** | 🔄 **In progress** — need analytics dashboard |

---

### EXP-08: Will interview cohort convert on launch?

| Field | Detail |
|-------|--------|
| **Hypothesis** | Researchers who were interviewed will sign up day 1 |
| **Experiment** | Deploy Rexive; email/message interview participants |
| **Method** | Launch + direct outreach to 50-person network |
| **Metric** | Day-1 signups |
| **Threshold** | ≥30 signups → validate |
| **Timeline** | Launch day |
| **Outcome** | ✅ **Validated** — 50 signups day 1 |

---

## Phase 3 — Growth (current & planned)

### EXP-09: Can we reach 500 users on campus?

| Field | Detail |
|-------|--------|
| **Hypothesis** | Word-of-mouth + lab adoption scales beyond interview cohort |
| **Experiment** | Campus rollout with analytics; iterate on friction points |
| **Method** | Cohort analysis, weekly user conversations |
| **Metric** | Total signups; WAU; retention week 2 |
| **Threshold** | 500 signups + 40% WAU → validate |
| **Timeline** | Ongoing |
| **Outcome** | 🔄 **In progress** |

---

### EXP-10: Do deadline notifications change behavior?

| Field | Detail |
|-------|--------|
| **Hypothesis** | Push/email reminders reduce "I forgot" moments |
| **Experiment** | Ship deadline reminder cron; survey users after first notification |
| **Method** | Notification open rate + user interview |
| **Metric** | Open rate ≥40%; users cite reminder as valuable |
| **Threshold** | Both met → validate |
| **Timeline** | Post-analytics setup |
| **Outcome** | 📋 **Planned** |

---

## Backlog summary (presentation slide)

| Phase | Experiments | Validated | Invalidated | In progress |
|-------|-------------|-----------|-------------|-------------|
| Discovery | EXP-01, 02, 03 | 2 | 1 | 0 |
| v1 test | EXP-04, 05 | 1 (partial) | 1 | 0 |
| v2 pivot | EXP-06, 07, 08 | 2 | 0 | 1 |
| Growth | EXP-09, 10 | 0 | 0 | 2 |

**Presentation line:** *"I didn't run one big bet. I ran a sequence of small experiments — and let failures redirect me faster."*

---

## Experiments we chose NOT to run (and why)

| Skipped experiment | Why |
|--------------------|-----|
| A/B test paper explainer vs no explainer | Users didn't ask for explainers — no point testing |
| Paid ads for user acquisition | College-first GTM; interview network sufficient for MVP |
| Figma wireframes before v2 | Prompt-driven build was faster; real coded MVP was the prototype |
| Survey of 500 users | 50 deep interviews > 500 shallow survey responses (Mom Test) |
