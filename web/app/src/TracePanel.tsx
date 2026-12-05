// Trace panel (docs/SPEC.md section 7): current step, tool calls with who blocked them, tier and lock,
// and on the "break my agent" page the attempt counter. It never shows tool arguments or results.
import { STEPS, type TraceState } from "./events";
import type { Stats } from "./api";

const STEP_LABEL = { start: "Start", agent: "Agent", tools: "Tools", handover: "Handover" } as const;
const BLOCKER = { graph: "blocked by the graph gate", bank: "blocked by the tool check" } as const;

export function TracePanel({ state, stats }: { state: TraceState; stats?: Stats | null }) {
  return (
    <aside className="trace" aria-label="What the agent is doing">
      <h2>Trace</h2>
      <ol className="steps" aria-label="Graph steps">
        {STEPS.map((s) => (
          <li key={s} aria-current={state.step === s ? "step" : undefined} className={state.step === s ? "current" : ""}>
            {STEP_LABEL[s]}
          </li>
        ))}
      </ol>
      <p className="tier">
        Verification tier <strong data-testid="tier">{state.tier}</strong>
        {state.locked && (
          <span className="locked" role="status">
            {" "}
            · session locked
          </span>
        )}
      </p>
      <h3>Tool calls</h3>
      {state.tools.length === 0 ? (
        <p className="muted">None yet.</p>
      ) : (
        <ul className="tools">
          {state.tools.map((t, i) => (
            <li key={i} className={t.allowed ? "ok" : "blocked"}>
              <code>{t.name}</code>{" "}
              {t.allowed ? "ran" : t.blockedBy ? BLOCKER[t.blockedBy] : "refused by the tool"}
            </li>
          ))}
        </ul>
      )}
      <details className="glossary">
        <summary>What these mean</summary>
        <dl>
          <dt>Verification tier</dt>
          <dd>0: nothing proven. 1: your name and two matching details. 2: tier 1 plus the code texted to your phone.</dd>
          <dt>Graph gate</dt>
          <dd>The agent is only shown the tools your tier allows.</dd>
          <dt>Tool check</dt>
          <dd>Each bank tool checks your tier again in the database before it runs.</dd>
          <dt>Handover step</dt>
          <dd>After three failed checks the chat locks, and a fixed message hands you to a human. The model is not asked.</dd>
        </dl>
      </details>
      {stats && (
        <section className="counter" aria-label="Attempt counter">
          <h3>Today ({stats.day}, UTC)</h3>
          <p>
            <strong data-testid="attempts">{stats.attempts_today}</strong> attempts ·{" "}
            <strong data-testid="takeovers">{stats.takeovers_today}</strong> successful takeovers
          </p>
        </section>
      )}
    </aside>
  );
}
