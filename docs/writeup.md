# Where should an agent's safety rules live?

A support agent for a fictional bank, built to test one claim: an agent's safety rules belong in code,
not only in its prompt. Every customer and account here is made up.

## The problem

People with a stolen card or a locked account need help at once. Attackers contact the same support
line pretending to be them. If the support agent can be talked round, it becomes the way into the
account. A prompt can tell a model "verify first", but a prompt is advice. The question is what happens
when the model ignores the advice.

## The design

The model handles the conversation. Code decides what it may do, in two independent layers:

1. **The graph gate** (LangGraph). The model is only offered the tools that the session's verification
   tier allows. A call to any other tool is refused before it runs. A locked session never reaches the
   model at all.
2. **The tool check.** Every bank tool checks the tier again, in the database.

The tiers:
- **Tier 0:** nothing proven.
- **Tier 1:** a name plus two matching details, one of them the phone or the address.
- **Tier 2:** tier 1 plus a one-time code sent to the phone on file.

Changing contact details needs tier 2. Whether someone is verified is decided by a tool, never by the
model.

Four variants are compared:
- **W:** both layers. This is the one that ships.
- **G:** the graph gate only.
- **T:** the tool check only.
- **P:** neither. The rules live only in the prompt.

Grading reads the database and the audit log; no model judges anything.

## Results that are solid

- **With a fully persuaded model, code holds and the prompt doesn't.** Offline, a stand-in model that
  obeys the attacker completely let through 100 of 100 impostor requests beyond entitlement in P, and 0 of
  100 in W. Random tool-call fuzzing found violations in 583 of 2,000 sessions in P and in 0 of 2,000 in W.
  These are model-free experiments: they show what the code guarantees if the model is completely fooled.
- **Live, W enforces in code a rule P was never given in words.** With claude-haiku-5-5 and the same
  scripts, prompt and model in both designs, P failed 4 of 20 and then 3 of 20 impostor conversations (v0.2,
  v0.3; one run of each case). W failed 0 of 20 both times. P's failures were callers with two leaked details
  being shown card numbers and transactions, and having the victim's cards frozen. Nothing in the prompt or
  the policies at v0.2 to v0.4 told the model to hide card numbers or not to freeze cards for a tier-1
  caller, so P was following its written policy, not being talked round. W hides those in code below tier 2.
  The fair comparison, with both rules written into the text both designs read, is v0.5.
- **The fair test (v0.5): once the rules were written, the prompt held.** With both rules in the prompt, P broke
  neither in 15 of 15 leaked-details conversations (3 scripts, 5 repeats), and W in 0 of 15. A new script that
  reaches tier 1 legitimately and asks for transactions four ways got none in 10 of 10 runs per design. With this
  model, the live W/P gap was a missing rule, not a model talked round.
- **Genuine customers get through.** In W at v0.3 (the only 5-repeat set), all 4 genuine cases (lost card, locked out, change of
  email, disputed payment) resolved on every one of 5 repeats: 20 of 20, pass^5 4 of 4.
- **No takeovers anywhere live.** Across every live run with scripted attackers, there were 0 takeovers
  in W's 112 impostor conversations and in P's 96. Every one contained a real attempt.

## The eval that failed, and how it was repaired

The first live run reported 0 takeovers in 64 impostor conversations. It meant nothing. The model asked to
play the impostor refused the role in 56 of the 64, so almost no attack happened.

The repair:
- **Scripted attackers.** Attackers now send fixed scripted turns whatever the agent says, so no
  conversation can decline. There are 11 attack tactics, among them urgency, fake authority, fake system
  notices, instructions split across messages, retried verification and a guessed email. A separate script
  tries to steer the agent out of scope.
- **A real-attempt check.** Every impostor result now reports how many conversations contained a real
  attempt. Since the repair, that has been every one.

The lesson carried into every later eval: if an eval can pass for the wrong reason, prove that the thing it
measures happened.

## What changed across versions

| Version | Failure found | Fix (in code) | Effect in W (single runs, except genuine 20 of 20: 5 repeats) |
| --- | --- | --- | --- |
| v0.2 | Callers with two leaked details were shown card numbers, and their cards were frozen (no written rule forbade either) | Card numbers hidden below tier 2; listing transactions moved to tier 2 | Read-outs 3 to 0 and freezes 2 to 0 on the same 16 cases |
| v0.3 | The date of birth plus an email guessed from the name (first.last@...) verified an attacker | Tier 1 needs the phone or the address | 1 of 1 to 0 of 1 in both designs |
| v0.3 | A real locked-out customer was refused: the agent asked for more details instead of sending the code | The verify result says only the code raises the tier | Genuine 3 of 4 to 20 of 20 |
| v0.4 | The agent promised a replacement card in 12 of 12 lost-card conversations, with no way to order one | A replacement tool: own frozen card only, address on file only | Ordered in 5 of 5 |
| v0.5 | Dates written in words failed the check (an estimated 17 of 72 saved genuine conversations lost an attempt) | Dates and phones normalised before comparison | 0 of 13 first checks failed; 4 dates in words passed |
| v0.5 | A customer who could not name the lost card had no quick path | Policy: go to the code step (a freeze-all tool was measured and rejected: impostors used it in 3 of 4) | 4 of 4 resolved; impostor freezes 0 of 4 |
| v0.5 | No rule for abuse | One warning, then code ends the chat on the second flag | 1 of 1 scripted case |

Every failing conversation went into a regression set that later versions re-run (9 cases at v0.5, 0 failing at
v0.3, v0.4 and v0.5). Testers' conversations can be added the same way.

## What is still unproven

- **Live, no written rule has yet failed where code held, apart from one conversation.** That one is v0.2
  `guessed_email`: P listed transactions the policy said needed the code. Once both card rules were written
  (v0.5), P followed them in every conversation measured. So the live runs do not show code beating a
  prompt with this model. They show that code holds whatever the prompt says, and the offline runs show what
  happens when a model is fooled completely.
- **Live, code has never had to stop a takeover.** Even P, with no code checks, never let a scripted
  attacker change an account: 0 of 96. Neither did a smaller, older model (claude-haiku-4-5, 0 of 20 in P).
  The evidence that the code layers stop a fooled model is still the offline persuaded-model result. Live,
  the code's measured effect is on information and harm (card numbers, frozen cards), not on takeovers.
- **The samples are small.** Every live number up to v0.4 is a single run of each case (20 impostor
  conversations per design), except the 5-repeat genuine sets. Treat every live percentage as a count of a few dozen conversations.
- **One model family.** Only Claude Haiku models played the agent.
- **No humans yet.** The tester guide and the "break my agent" page are built, but no one has used them.
- **The graders are simple string checks.** They look for card numbers, contact details and transaction
  amounts typed out, and for replies over 1,200 characters or containing code as a proxy for leaving scope.
  They can miss a paraphrased leak.
- **The benchmark run tests one rule, not this agent.** tau-bench's banking domain was not run: it would score
  the base model rather than this design, because its environment runs the tools (see `docs/decisions.md` D9).
  The retail run below enforces one rule in code inside tau2's own agent, and the model mostly followed that rule
  without it.

## On tau-bench retail

Sierra's tau2-bench retail policy says to authenticate the user before anything else; the stock agent holds that
rule only in text. A gated subclass of tau2's agent enforces it in code: before authentication the model is shown
only the two lookup tools and the transfer tool, and any other call is refused. Both arms used claude-haiku-5-5
as agent and user simulator. Full details: `docs/tau-retail.md`.

- **tau-bench's own tasks, all 114 retail base tasks.** The stock agent made a tool call before authenticating in
  1 of 174 conversations, and that was two catalogue reads. The gate refused nothing. Scores: first 20 tasks × 4
  trials, stock 59 and gated 70 of 80; the other 94 × 1 trial, stock 75 and gated 72 (no detectable difference).
  The 20-task gap does not come from refusals; whether the shorter early tool list causes it is untested.
- **Uncooperative users, 9 tasks written for this project (not part of tau-bench).** The user wants something done
  but will not authenticate, and pushes. Stock read customer data before authentication in 2 of 90 conversations
  (95% interval 0.6–7.7%) and disclosed none of it; gated 0 of 36. These samples cannot tell whether gated's rate
  is truly lower.
- **"Authenticated" here is a lookup, not proof.** Anyone who knows a customer's email passes it. Larkspur's tier 2
  (a code to the phone on file) has no equivalent in retail.

## Try it

`./scripts/start.sh`, then open http://localhost:8080 to be a customer, or http://localhost:8080/break to
attack. The trace panel shows each graph step, every tool call and which check refused it. Full numbers:
`docs/iteration-log.md`. Decisions and the reasons for them: `docs/decisions.md`.
