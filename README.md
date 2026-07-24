<p align="center">
  <img src="assets/avatar.png" width="110" alt="Sam — Your English Friend">
</p>

<h1 align="center">Sam — Your English Friend</h1>

<p align="center">
  A 60-day English speaking course — streaks, levels, spaced repetition —<br>
  hidden inside a daily chat with a friend. Shipped as a ChatGPT Custom GPT. No code, no server.
</p>

<p align="center">
  <a href="https://chatgpt.com/g/g-6a62eb5bf3d48191a39c4bef1e67e20c">
    <img src="https://img.shields.io/badge/▶_Try_Sam_live-10a37f?style=for-the-badge&logo=openai&logoColor=white" alt="Try Sam live">
  </a>
</p>

<p align="center">
  <img src="assets/demo.gif" width="760" alt="Sam demo — first-run onboarding">
</p>

<p align="center"><sub>First run: Sam asks for your progress card, then onboards you like a friend — using your name, reacting to your job, one question at a time.</sub></p>

---

I'm an AI-native PM. I build these to think in public about **AI product design and evaluation** —
how you turn a fuzzy learner problem into a system with clear behavior, and how you'd *prove* it works.
This one is a full product built on nothing but a prompt, a small retrieval corpus, and an
externalized-memory trick. Here's how I reasoned through it.

## Who it's for (and what I optimized for)

| | |
|---|---|
| **Target user** | An adult who can *read* English but *freezes when speaking* — the school-English learner who understands more than they can produce. |
| **Core insight** | This is a **confidence + fluency** problem, not a vocabulary one. That single reframe drives every decision below. |
| **North-star metric** | **Words spoken per session** (talk-time), not accuracy. Optimizing accuracy makes an anxious learner talk *less*. |
| **Guardrail metric** | **False-correction rate** — how often the tutor "corrects" something the learner actually said right. Left unchecked, this is what kills trust in every AI speaking app. |
| **Non-goals** | Not a grammar checker. Not pronunciation scoring. Not a reading tutor. Not a thin chatbot wrapper. |

## What I studied first

Before writing a line of prompt, I mapped how the category leaders teach speaking:

| App | Pattern I borrowed |
|-----|--------------------|
| **Speak** | Phrase-first curriculum; **removes learner choice** to cut decision fatigue |
| **Duolingo Max** | Guided practice for beginners → open conversation later |
| **Duolingo** | Streaks + XP (a 7-day streak → **3.6× retention**); the XP target ends the session |
| **ELSA** | Phoneme-level pronunciation scoring |

Then the failure modes every teardown repeats: AI **mishears accented speech** and returns
*confidently wrong* corrections; feedback is surface-level with no explanation; topics repeat until
learners quit around week 3; the whole thing feels mechanical. My design is mostly a reaction to
that list — **lean into what an LLM friend does best (remember your life, talk like a person) and
refuse to fake the one thing it can't do: hear you.**

## The design bets

- **Friend outside, curriculum inside.** A warm 10-minute chat on the surface; a 5-phase, 100-point
  session engine underneath that the learner never sees named. Gamification that doesn't *feel* like
  gamification.
- **Two correction regimes** — the decision I'd defend hardest. Repeat-after-me drills correct
  *instantly*; free conversation is *never* interrupted (errors surface as a max-3 recap at the end).
  Interrupting a learner mid-thought is the exact thing that causes the freeze, so timing of feedback
  matters more than the feedback itself.
- **Never comment on pronunciation.** The tutor receives a transcript, not audio — so any
  pronunciation note is hallucinated. I made this a hard rule and turned the industry's worst failure
  mode into a trust advantage.
- **Each level changes the *mechanic*, not the topics** — echo drill → upgrade-your-own-words → the
  tutor interrupts you → talk *around* a word you don't know. That last skill is the real endpoint:
  continuing when you're stuck is what separates speaking from studying.

## How it works (the AI-systems view)

```
Learner pastes Progress Card ─► reads day / level / recurring mistakes / personal facts
      (or says "hi")                          │
                                              ▼
                     retrieves the day's lesson  ─►  runs the 5-phase session
                                              │
                                              ▼
                                emits an updated Progress Card
```

Two patterns I leaned on deliberately:

- **Deterministic RAG.** The 60 lessons are a retrieval corpus, but retrieval is keyed on the *day
  number*, not embedding similarity — the correct lesson is knowable, so I skipped vector search and
  got 100% retrieval precision for free. Right-sizing the retrieval mechanism to the problem.
- **Externalized memory.** A Custom GPT is stateless across chats, so the **Progress Card is the
  database** — a ~15-line block the learner pastes back each session carrying day, streak, a "leech
  list" of their recurring errors (spaced repetition), and an *About Me* block. The learner literally
  carries their own state; that's what makes day 40 feel like a friendship, not session 40.

## Prompt engineering: the real constraints

- **8,000-character instruction cap.** My full prompt was ~13k chars and got rejected. I compressed to
  **7,998** by cutting redundancy — not features — and moved the 60 lessons out of the prompt into the
  retrieval corpus. Prompt budget is a real engineering constraint, not an afterthought.
- **The validator is the hard part.** The repeat-after-me check is where accent apps fail. Instead of
  "compare words," the tutor runs an explicit decision procedure and corrects in only one bucket:

  | Bucket | Action |
  |--------|--------|
  | **RIGHT** | Name the *specific* thing done right — never just "correct" |
  | **LIKELY MIS-HEARING** (dropped *the*, homophone, garbled name) | Treat as the app's fault; never correct |
  | **ONE REAL SLIP** | The *only* correction — point at that one word + a reason |
  | **MOSTLY LOST / froze** | Don't call it wrong; re-say slowly, split into halves |

  Tie-breaker: *when unsure, assume they were right — better to miss a real error than invent one.*

## How I'd know it works (evals)

Building the product is half the job; proving it behaves is the other half. I'd evaluate on two layers.

**1. Outcome metrics — instrumented by the product itself.** The Progress Card already logs the
numbers that matter, so the tool measures its own outcomes:
- **Talk-time / session** (north star) — is the learner producing more language over time?
- **Streak + return rate** — did the retention design (open loops, streak-freeze) actually work?
- **Leech burn-down** — are recurring errors dropping out of the card week over week?

**2. Behavioral evals — does the tutor obey its own rules?** Every hard rule is a testable assertion.
I built a runnable eval for the hardest one — the validator — in [`evals/`](evals/): **29 labeled
`(target, attempt)` cases** scored against the prompt as a 4-way classifier, with minimal pairs on the
tricky boundary (a homophone like *two→to* must not be corrected; a real slip like *woke→wake* must be):

| What I'd test | Metric | Why it matters |
|---|---|---|
| Validator bucketing | Bucket accuracy | Correctness of the core mechanic |
| Accented / ASR-garbled inputs | **False-correction rate** | The guardrail metric — the whole design bet |
| Recap corrections | ≤ 3, every time | Protects an anxious learner from overload |
| Voice turns | Zero markdown | Anything formatted gets read aloud in voice mode |
| No-card first run | Onboarding, not a lesson | First-run correctness |

The harness ([`evals/run_eval.py`](evals/run_eval.py), stdlib-only) reports the number I'd hold the
product to — **false-correction rate** (correcting a learner who was right) — plus a confusion matrix.
The buckets above aren't just prompt instructions; **they're the eval rubric.** Designing the behavior
and designing the test for it are the same act.

## Try it · Build it

**Try:** open **[Sam](https://chatgpt.com/g/g-6a62eb5bf3d48191a39c4bef1e67e20c)**, tap a starter, use **voice mode on mobile** ~10 min/day, and paste the card back tomorrow.

**Build:** ChatGPT → *Create → Configure* → paste `gpt/instructions.txt`, upload `gpt/knowledge/`, set the avatar, turn off Web Search / Image Gen / Code Interpreter. Field-by-field guide in [`docs/`](docs/).

## What I'd do next

- Run the [eval set](evals/) against Sam's live model each time the prompt changes, and grow it past the validator into the recap and level-switch behaviors.
- Instrument a real retention cohort and check the north-star metric against the design bets.
- Day-60 certificate; weekly-review session that replays the week's leeches.

## Honest limitations

No pronunciation feedback (structural — pair with ELSA). No push notifications (the open loop
mitigates it). No real social pressure — an AI removes the panic of a human listener, so real people
are still necessary. I'd rather name these than pretend the product does more than it does.

---

<sub>Built by Ruthwik Arepelly — AI-native PM. Research → product design → prompt engineering → deploy → eval. The GPT is the receipt; this repo is the thinking.</sub>
