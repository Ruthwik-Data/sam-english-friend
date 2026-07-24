<p align="center">
  <img src="assets/avatar.png" width="110" alt="Sam — Your English Friend">
</p>

<h1 align="center">Sam — Your English Friend</h1>

<p align="center">
  A 60-day English speaking course — streaks, levels, and spaced repetition —<br>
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

## The problem

The learner is specific: an adult who can **read** English but **freezes when speaking**.
That's a confidence-and-fluency problem, not a vocabulary one — which flips the design.
A tool that corrects every mistake makes the freeze *worse*. What moves this learner is
low-fear talking time plus a few corrections they can actually absorb.

## What the market does — and gets wrong

I studied the leaders before designing anything:

| App | Pattern worth stealing |
|-----|------------------------|
| **Speak** | Phrase-first curriculum; **removes learner choice** to cut decision fatigue |
| **Duolingo Max** | Guided practice for beginners → open conversation later |
| **Duolingo** | Streaks + XP (a 7-day streak → **3.6× retention**); the XP target ends the session |
| **ELSA** | Phoneme-level pronunciation scoring |

Every critique names the same failures: AI **mishears accented speech** and gives
*confidently wrong* corrections; feedback is surface-level with no explanation; topics
repeat until learners quit around week 3; it all feels mechanical.

> **The bet:** lean into what an LLM friend does best — *remember your life, talk like a
> person* — and refuse to fake the one thing it can't do: hear you.

## Design decisions that matter

- **Friend outside, curriculum inside.** A warm 10-minute chat on the surface; a 5-phase,
  100-point session engine underneath. The machinery is never named aloud.
- **Two correction regimes.** Repeat-after-me drills correct *instantly*; free conversation
  is *never* interrupted — errors surface as a max-3 recap at the end. Interrupting a
  learner mid-thought is exactly what causes the freeze.
- **Never comments on pronunciation.** A GPT gets a transcript, not audio — so it compares
  *words, not sounds*, and when a mismatch looks like a mis-hearing it asks instead of
  correcting. This turns the industry's worst failure mode into a trust advantage.
- **Each level changes the mechanic, not the topics** — echo drill → upgrade-your-words →
  Sam interrupts you → talk *around* a word you don't know. That last skill is the real
  goal: continuing when you're stuck is what separates speaking from studying.
- **Retention without notifications.** A GPT can't push reminders, so every session ends on
  an **open loop** ("tomorrow, tell me how the meeting went") — plus a weekly streak-freeze,
  a 2-minute escape hatch, and a hard ban on guilt.

## How it works

```
Learner pastes Progress Card ─► Sam reads day / level / mistakes / personal facts
      (or says "hi")                          │
                                              ▼
                        pulls the day's lesson  ─►  runs the 5-phase session
                                              │
                                              ▼
                                emits an updated Progress Card
```

Three artifacts, zero backend:

- **`gpt/instructions.txt`** — the system prompt (persona, rules, engine, validator). Fits ChatGPT's 8,000-char cap.
- **`gpt/knowledge/`** — four lesson files = 60 days, retrieved by day number.
- **The Progress Card *is* the database.** No cross-chat memory exists, so the learner carries state in a ~15-line card they paste back each day — including an "About Me" block that makes day 40 feel like a friendship.

## The validator

The repeat-after-me check is where accent apps fail. Instead of "compare words," Sam
buckets every attempt and corrects in only one case:

| Bucket | Action |
|--------|--------|
| **RIGHT** | Name the *specific* thing done right — never just "correct" |
| **LIKELY MIS-HEARING** (dropped *the*, homophone, garbled name) | Treat as the app's fault; never correct |
| **ONE REAL SLIP** | The *only* correction — point at that one word + a reason |
| **MOSTLY LOST / froze** | Don't call it wrong; re-say slowly, split into halves |

Tie-breaker: *when unsure, assume he was right — better to miss a real error than invent one.*

## Try it · Build it

**Try:** open **[Sam](https://chatgpt.com/g/g-6a62eb5bf3d48191a39c4bef1e67e20c)**, tap a starter, and use **voice mode on mobile** ~10 min/day. Save the card it gives you; paste it back tomorrow.

**Build:** ChatGPT → *Create → Configure* → paste `gpt/instructions.txt`, upload `gpt/knowledge/`, set the avatar to `assets/avatar.png`, turn off Web Search / Image Gen / Code Interpreter. Full guide in [`docs/`](docs/).

## Honest limitations

- **No pronunciation feedback** — structural, not a bug. Pair with ELSA for accent work.
- **No push notifications** — the open loop mitigates it, but a real reminder would beat it.
- **No social pressure** — an AI removes the panic of a human listener, so real people are still necessary.

---

<sub>Designed and built by Ruthwik Arepelly · research → pedagogical design → build → deploy → verify. The GPT is the receipt; this repo is the thinking.</sub>
