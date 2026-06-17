# Rexive — Product Journey Context (for presentation)

> Saved from founder narrative, Jun 2026. Use with mentor session slides to build PM framework presentation.

---

## Origin

- **Semester 3 DBMS project**: Team built "social media for researchers" — feed of relevant papers, visual explainers, org/lab registration, opportunities.
- **PayPal mentorship**: Mentor picked Rexive as problem statement but pushed back to **step zero** — define the problem properly (10 words).
- **Initial instinct**: "Think → vibe code → deploy." Mentor forced **discovery before solution**.

---

## Discovery Phase (REAL — strong evidence)

### Mom Test

- Read *The Mom Test* (~2 days), highlighted + notes
- Key learnings: never talk about solution; seek negative signals; don't look for validation

### Interview prep evolution

1. ChatGPT: 10 questions × 3 cohorts (professors, PhD, undergrad)
2. User researcher at Infosys subsidiary (met at bar): laughed at over-engineered script
  - **Advice**: 4 general questions for all cohorts; let them lead; record everything; transcribe with Sarvam AI
3. Final approach: 4 open questions, `hmm hmm hmm` listening, minimal steering

### First interview (failure → lesson)

- PhD TA at coffee corner; recorded without consent when she said no
- Caught, deleted recording, apologized — relationship never recovered
- **Lesson**: trust > data; always explicit consent

### 50 interviews in 5 days (REAL)

- Consent forms; recordings emailed to participants; Sarvam AI transcription
- Locations: mess, cafeterias, office hours, labs, tapri
- Cohorts: professors, PhD researchers, undergrad/M.Tech — diverse domains
- 3 notebooks: professors | PhD | undergrad
- Excel/LLM insights mostly unused except memory-lane lookup ("what did X say about Y?")

### Problem definition

- Took ~2 months to land on **4 words** (mentor wanted 10): effectively **"social media for researchers"** — mentor unimpressed
- From transcripts: **6 pain points** → mentor helped pick **3** using:
  1. Could implement
  2. Users mentioned unprompted
  3. Intuition it might work

---

## Build Phase v1 (vibe code — mostly WRONG direction)

- Returned to original Rexive codebase; implemented many features from interview hints
- **User testing with original + fresh interviewees**: nobody loved it; polite pseudo-praise ("yeh kya karta hai")
- **One exception**: simple **social/feed** feature got genuine positive reaction — eyes lit up
- Realization: lots of tech, no plan; feature factory without focus

### Side journey — South Park Commons (Gurgaon)

- Met founders smoking outside; comfortable with `hmm hmm` conversations
- Summer intern: **Product Analyst** (not full-stack)
- Learnings:
  - Product ≠ tech-first; **why → what → how**
  - "Technology ke peeche mat bhaago, user behavior ke peeche bhaago"

---

## Pivot — Focus on ONE thing (REAL turning point)

### The one feature users actually wanted

**Venue/deadline tracking** — researchers follow 10+ venues across websites/emails; deadlines change; extensions happen; they miss opportunities.

**Solution**: One place for all venues + simple recommendation by research profile.

### Rebuild approach

- Stripped everything except core venue/feed feature
- **Plan → research → prompt → build** (not vibe-first)
- Returned to users: this time got **real criticism** (good sign)
- Quote internalized: *"Tarif woh karenge jinhe farak nahi padta; galti tab batayega jab genuinely chahein tum better bano"*

### Mindset shift

- From "billions" → **"10–15 log use kar lein"**
- Deployed → **50 signups day 1** (initial interview cohort)
- Active users; iterative fixes from ongoing conversations
- **Goal**: 500 users from college; analytics; then revisit other pain points

---

## What Rexive is NOW (product)

**Research discovery platform** — personalized fellowships, grants, **venues**, conferences based on research profile.


| Layer    | Stack                           |
| -------- | ------------------------------- |
| Frontend | Vite + React 19 + TS + Tailwind |
| Auth     | Firebase (Google)               |
| API      | FastAPI                         |
| DB       | Supabase + pgvector             |
| Deploy   | Vercel + Railway                |


**Core live features:**

- Personalized "For You" feed (vector recommendations)
- Venues browse/follow/dashboard/deadlines
- Fellowships browse/follow
- Onboarding wizard (research profile)
- Notifications + deadline reminders (cron)
- ~50 day-1 signups from interview network

---

## Presentation framing: REAL vs TO RETROACTIVELY FRAME

### Genuinely done (lead with these)


| PM activity               | Evidence                                                      |
| ------------------------- | ------------------------------------------------------------- |
| Problem discovery         | 50 user interviews, Mom Test, consent process                 |
| Qualitative synthesis     | Sarvam transcripts, 3 cohort notebooks                        |
| Pain point prioritization | 6 → 3 with mentor criteria                                    |
| Solution validation       | Two rounds of user testing (v1 fail, v2 criticism = progress) |
| MVP scoping               | Cut to one feature; rebuild from ground                       |
| Launch + iteration        | Deployed, 50 signups, ongoing user feedback loop              |
| Mindset / frameworks      | Mom Test, jobs-to-be-done-ish listening, user behavior > tech |


### Can be "structured" for slides (was implicit, not formal)

- Formal 10-word problem statement workshop
- Structured empathy maps / personas (data exists in interviews)
- PRD / user stories document
- Competitive analysis slide
- Metrics framework (now adding analytics for 500-user goal)
- Roadmap with phases (Phase 1 venues, Phase 2 fellowships, Phase 3 org features)
- Explicit RICE/ICE prioritization matrix (mentor's 3 criteria ≈ this)
- Wireframes before v2 (may have been prompts not Figma)

### Original vision NOT shipped (honest but don't lead)

- Paper visual explainers / video summaries
- Org/lab self-registration portal
- Full researcher social network
- "Billions" market thesis

---

## Narrative arc for presentation ("story of learning")

1. **Hubris**: Built first, assumed problem solved (DBMS project)
2. **Humility**: Mentor sends back to discovery; 10-word problem exercise
3. **Method**: Mom Test, 50 interviews, trust lesson, Sarvam pipeline
4. **False victory**: v1 demo — polite noise, one real signal (feed/venues)
5. **Clarity**: SPC internship — product thinking vs builder thinking
6. **Focus**: One feature, rebuild with intention, criticism as compass
7. **Traction**: 50 users, iterating toward 500
8. **Lesson**: Finding what to build > building fast

---

## Related files (same folder)


| File                        | Purpose                                               |
| --------------------------- | ----------------------------------------------------- |
| `README.md`                 | Folder index and workflow                             |
| `framework-coverage-map.md` | All 5 mentor modules → Rexive mapping (REAL vs FRAME) |
| `presentation-outline.md`   | 18-slide deck draft                                   |
| `extracted/`                | Searchable text from mentor PDFs                      |


## Open items

- [x] Upload mentor session slides → mapped in `framework-coverage-map.md`
- [x] Build slide deck structure → `presentation-outline.md` (16 slides, story-first)
- [x] Decide what to fake vs frame → marked REAL / FRAME / LIGHT in framework map
- [x] Create retroactive artifacts (VPC, assumption matrix, experiment backlog) → `artifacts/`
- [ ] Collect physical artifacts (see Slide 2 of outline — 9 items)
- [ ] Build final slide deck (Google Slides / PPT)
- [ ] Add signup/usage graph once analytics are set up