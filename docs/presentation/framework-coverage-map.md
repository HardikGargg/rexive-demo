# Framework Coverage Map — PayPal PM Academy → Rexive

Maps every taught framework to your Rexive journey.  
Legend: **REAL** = genuinely done | **FRAME** = retroactively structure what was implicit | **LIGHT** = brief mention only

---

## Module 1 — Customer Value, OKRs & Risk Frameworks

| Framework | Rexive application | Evidence | Status |
|-----------|-------------------|----------|--------|
| PM Venn (Business / Tech / UX) | Started tech-only (DBMS vibe code); discovery added UX; college deployment = lean business case | DBMS project → 50 interviews → pivot | **REAL** |
| Customer Value vs Business Value | Users save hours tracking venues; business value = college adoption → future B2B labs | Interview pain: 10+ sites, missed deadlines | **REAL** |
| Value Proposition Canvas | Jobs: track deadlines, find venues. Pains: fragmented sources, extensions. Gains: peace of mind, no missed submissions | 50 interview transcripts | **FRAME** — data exists, canvas not formally drawn |
| Why products fail (no market need) | v1 had features nobody wanted; polite praise = false signal | User testing round 1 | **REAL** |
| OKRs | O: Make venue tracking effortless for researchers. KR: 50 signups ✓, 500 users, weekly active rate, deadline reminder open rate | 50 day-1 signups; goal 500 | **FRAME** — goals were real, OKR format wasn't |
| Four Risk Categories | Value: high (v1 failed). Usability: medium (onboarding iterated). Feasibility: low (you built it). Compliance: medium (consent, data) | v1 vs v2, consent forms, Firebase auth | **REAL** |
| Risk Prioritization Matrix | #1 risk: "Do researchers want this?" → 50 interviews. #2: "Will they use our version?" → prototype tests | Interview + validation rounds | **FRAME** — done intuitively, not plotted |

### Rexive VPC (for slide — retroactive but honest)

**Customer profile — PhD / early-career researcher**
- **Jobs:** Find relevant venues, never miss a deadline, discover fellowships
- **Pains:** 10+ websites, email chaos, deadline extensions, no single view
- **Gains:** Confidence nothing is missed, more time for actual research

**Value map — Rexive MVP**
- **Products:** Venue dashboard, personalized feed, follow + notifications, fellowships
- **Pain relievers:** One place for all venues, deadline countdowns, profile-based recommendations
- **Gain creators:** Automated reminders, discovery feed, reduced cognitive load

### Rexive OKRs (for slide)

**Objective:** Make academic opportunity tracking effortless for college researchers

| Key Result | Target | Current |
|------------|--------|---------|
| Active users from interview cohort | 50 | ✅ 50 signups day 1 |
| Expand to full college network | 500 users | In progress |
| Weekly active rate among signups | 40% | Add analytics |
| Users following ≥3 venues within 7 days | 60% | Add analytics |

---

## Module 2 — Discovery Mindset & Discovery Techniques

| Framework | Rexive application | Evidence | Status |
|-----------|-------------------|----------|--------|
| Solution-first vs Problem-first | "Social media for researchers" (solution) → mentor reset → 50 interviews (problem) | Full story arc | **REAL** |
| Discovery Mindset (7 beliefs) | Hypotheses not facts; evidence beats opinions; small experiments | Mom Test, v1 fail, v2 pivot | **REAL** |
| Problem Statement (WHO/WHAT/WHEN/WHY/HOW) | WHO: researchers. WHAT: miss deadlines across fragmented sources. WHEN: submission season. WHY: career impact. HOW: spreadsheets, email, memory | Interviews | **FRAME** — took 2 months for 4 words; now formalize |
| Assumption Stack (D/V/F) | Desirability: do they want unified tracking? Viability: college-first GTM. Feasibility: vector rec + venue ETL | Built and shipped | **REAL** |
| Assumption Mapping 2×2 | Critical unknown: "Will they use OUR product?" tested via v1 demo | User testing | **FRAME** |
| User Interviews | 50 interviews, 3 cohorts, diverse domains, consent forms | Core of your story | **REAL** |
| Mom Test | Read book, applied rules, past behavior questions, 4 open questions | Story + mentor mention | **REAL** |
| Prototype Testing | v1 (coded prototype) → fail. v2 (focused MVP) → real criticism | Two validation rounds | **REAL** |
| Data Analysis | Sarvam transcripts, 3 notebooks; post-launch: setting up analytics | Transcripts real; product analytics upcoming | **PARTIAL** |
| Competitive Analysis | Researchers use WikiCFP, CCF-Deadlines, email lists, spreadsheets — not one product | Interview + Rexive ETL sources | **FRAME** — implicit, not a slide deck |
| Experiment Backlog | H1: researchers miss deadlines → interviews. H2: they'll use unified feed → prototype. H3: recommendations help → vector MVP | Sequential validation | **FRAME** |

### Rexive Problem Statement (formal — for slide)

| | |
|---|---|
| **WHO** | PhD students, M.Tech researchers, and professors at Indian universities |
| **WHAT** | They lose track of conference/journal deadlines across fragmented sources |
| **WHEN/WHERE** | During submission seasons; checking 10+ venue sites and email threads |
| **WHY** | Missed deadlines = missed publications, grants, and career opportunities |
| **CURRENT COPING** | Bookmark folders, spreadsheets, CCF-Deadlines, WikiCFP, email alerts, memory |

### Rexive 10-word problem (mentor exercise)

> **Researchers miss deadlines tracking venues across fragmented sources.**

(Better than "social media for researchers" — mentor would approve this version.)

---

## Module 3 — AI in Product Thinking

| Framework | Rexive application | Evidence | Status |
|-----------|-------------------|----------|--------|
| AI is capability, not strategy | Original idea: AI paper explainers (strategy-first). Shipped: vector rec (AI invisible) | Pivot story | **REAL** |
| When AI makes sense | Personalization via embeddings — pattern matching at scale across 1,700+ venues | `sentence-transformers`, pgvector, `match_discovery` RPC | **REAL** |
| AI Opportunity Assessment | Venue rec: high pain (4/5), high suitability (5/5), good data (venue catalog), high error tolerance (user can ignore bad rec) | Architecture in README | **FRAME** — score retroactively |
| AI Risk (accuracy, trust, bias) | Wrong venue rec = low stakes. Interview recording consent = trust lesson | First interview failure | **REAL** |
| Sarvam AI for transcripts | Used AI for interview synthesis pipeline | Your workflow | **REAL** |
| Responsible AI | Consent forms, recordings emailed to participants, deleted on request | Post-first-interview process | **REAL** |
| AI NOT shipped | Paper summarization, video explainers — correctly deprioritized | Original vision cut | **REAL** — shows good PM judgment |

### Rexive AI use cases (for slide)

| Use case | Shipped? | Rationale |
|----------|----------|-----------|
| Vector-based venue/fellowship recommendations | ✅ Yes | High pain, good data, low error cost |
| Interview transcription (Sarvam) | ✅ Yes | Internal tool, accelerates discovery |
| Paper visual explainers | ❌ No | High trust requirement, users didn't ask for it |
| LLM insight notebooks | ⚠️ Tried | Used for memory lookup only — vanity artifact |

---

## Module 4 — Regulatory & Compliance Frameworks

| Framework | Rexive application | Evidence | Status |
|-----------|-------------------|----------|--------|
| Compliance as trust | First interview: broke trust by secret recording — never again | Core story lesson | **REAL** |
| Data protection / consent | Consent forms for all 49 subsequent interviews; recordings shared with participants | Interview process | **REAL** |
| GDPR-style rights | Firebase auth, user profiles, email notifications — need privacy policy | Product today | **LIGHT** — mention college deployment scope |
| Privacy by design | Interview data: personal use only, not public, emailed to participant | Stated in consent | **REAL** |

**Note:** Module 4 is FinTech-focused. For Rexive, reframe as **research ethics & data trust** rather than PCI-DSS/AML. One slide max — your consent story is stronger than forcing financial compliance.

---

## Module 5 — API & Agentic Product Thinking

| Framework | Rexive application | Evidence | Status |
|-----------|-------------------|----------|--------|
| Beyond the UI / systems thinking | FastAPI backend, Supabase, cron jobs for deadline refresh + reminders — product works when user isn't looking | `server/`, cron endpoints | **REAL** |
| UI vs API products | Rexive is UI-first, but deadline refresh is an automated backend system | `deadline_refresh.py`, Railway cron | **REAL** |
| API product thinking | REST API (`/api/v1/*`), Firebase JWT auth, versioned routes | `server/main.py` | **LIGHT** |
| Agentic workflows | Daily cron: fetch CCF-Deadlines, WikiCFP, direct sources → update DB → notify users | Venue ETL + notification system | **REAL** — frame as "autonomous deadline monitoring" |
| Success metrics for systems | Deadline refresh accuracy, notification delivery, cron uptime | Operational, not yet dashboarded | **FRAME** |

---

## Product Cycle — End-to-End Map

```
Phase               Framework(s)                    Rexive beat
─────────────────────────────────────────────────────────────────
Ideation            Solution-first (anti-pattern)   DBMS "social media for researchers"
Reset               Problem statement, 10 words     Mentor pushback
Discovery           Mom Test, interviews, Mom Test  50 interviews, Sarvam transcripts
Define              VPC, pain prioritization        6 → 3 pain points
Assumption test     Assumption stack, experiments   v1 build → user test → FAIL
Learn               Value risk validated            One feature got eye contact (venues)
Reframe             Customer value, focus           Strip everything except venues/feed
Build v2            Prototype testing, AI assessment Plan → research → prompt → build
Validate v2         Mom Test (criticism = good)     Users gave real faults
Launch              OKRs                            50 signups day 1
Iterate             Build-measure-learn             Fixing small issues, goal 500
```

---

## What to emphasize vs lightly touch

### Lead with (strongest evidence)
1. Solution-first failure → discovery reset
2. 50 interviews + Mom Test + consent/trust lesson
3. v1 validation failure → pivot to one feature
4. v2 validation (criticism as signal)
5. Launch traction (50 users)
6. AI used thoughtfully (embeddings, not hype)

### Structure retroactively ( credible, data-backed)
1. Problem statement (5W framework)
2. Value Proposition Canvas
3. OKRs for launch + 500-user goal
4. Assumption matrix + experiment backlog
5. AI opportunity assessment for recommendations

### Mention briefly
1. Module 4 financial compliance → reframe as research ethics
2. Module 5 API PM → mention cron/automation backend
3. Competitive analysis (fragmented tools, not one competitor)

### Do not claim
1. Formal PRD or Figma wireframe process
2. Quantitative A/B tests
3. RICE scoring spreadsheet
4. Org/lab portal (deferred, not shipped)
