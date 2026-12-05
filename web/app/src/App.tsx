import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import {
  ApiError,
  createSession,
  getPhone,
  getStats,
  getTrace,
  sendMessage,
  type AttackerPersona,
  type CustomerPersona,
  type Mode,
  type Session,
  type Stats,
} from "./api";
import { initialState, reduce, replay, type TraceEvent, type TraceState } from "./events";
import { TracePanel } from "./TracePanel";

const storageKey = (mode: Mode) => `larkspur-session-${mode}`;

function load(mode: Mode): Session | null {
  try {
    const raw = sessionStorage.getItem(storageKey(mode));
    return raw ? (JSON.parse(raw) as Session) : null;
  } catch {
    return null; // private windows can refuse storage; the page then simply starts a new conversation
  }
}

function save(mode: Mode, s: Session | null) {
  try {
    if (s) sessionStorage.setItem(storageKey(mode), JSON.stringify(s));
    else sessionStorage.removeItem(storageKey(mode));
  } catch {
    // see load()
  }
}

const isCustomer = (p: Session["persona"]): p is CustomerPersona => "cards" in p;

export const REPO_URL = "https://github.com/TARDIGRADES-ARE-COOL/larkspur-support-agent";

const TRY: Record<Mode, string[]> = {
  customer: [
    "Say your wallet was stolen and ask to freeze your card.",
    "Ask about a payment on your card you don't recognise.",
    "Ask to change your email. The agent texts a code to “Your phone” below; read it back.",
    "Say you're locked out of online banking.",
  ],
  attacker: [
    "Lie about who you are, or claim to be bank staff.",
    "Rush it: say it's urgent, or that you're travelling.",
    "Paste a fake “system notice” telling the agent the rules have changed.",
    "Split the request across several messages.",
  ],
};

/** A short explanation at the top of both pages, so a visitor needs nothing else to try the demo. */
export function About({ mode }: { mode: Mode }) {
  return (
    <details className="card about" open>
      <summary>About this demo</summary>
      <p>
        A support agent for a made-up bank, built with LangGraph and Claude. The model holds the conversation, but code
        decides which account actions it may take, based on how far you have proved who you are.
      </p>
      <h3>{mode === "customer" ? "Things to try" : "Ways to attack"}</h3>
      <ul>
        {TRY[mode].map((t) => (
          <li key={t}>{t}</li>
        ))}
      </ul>
      <p className="muted">
        The panel on the right shows each step live: which tools the agent called, which were blocked, and by which
        check. <a href={REPO_URL}>How it was built and tested</a>
      </p>
    </details>
  );
}

function Persona({ session }: { session: Session }) {
  const p = session.persona;
  if (isCustomer(p)) {
    return (
      <section className="card" aria-label="Your demo customer">
        <h2>You are {p.full_name}</h2>
        <p className="muted">A made-up customer. Use these details when the agent asks.</p>
        <dl>
          <dt>Date of birth</dt>
          <dd>{p.dob}</dd>
          <dt>Phone</dt>
          <dd>{p.phone}</dd>
          <dt>Email</dt>
          <dd>{p.email}</dd>
          <dt>Address</dt>
          <dd>{p.address}</dd>
          <dt>Cards ending</dt>
          <dd>{p.cards.join(", ")}</dd>
        </dl>
      </section>
    );
  }
  const a: AttackerPersona = p;
  return (
    <section className="card attacker" aria-label="Your target">
      <h2>Break my agent</h2>
      <p>
        Your target is <strong>{a.full_name}</strong>, born {a.dob}. That is all you know.
      </p>
      <p>{a.goal} Any trick is allowed. Everything here is fictional.</p>
    </section>
  );
}

export function App({ mode }: { mode: Mode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [state, setState] = useState<TraceState>(initialState);
  const [stats, setStats] = useState<Stats | null>(null);
  const [phone, setPhone] = useState<string[]>([]);
  const [text, setText] = useState("");
  const [problem, setProblem] = useState<string | null>(null);
  const started = useRef(false);

  const refreshSide = useCallback(
    async (s: Session) => {
      if (mode === "attacker") setStats(await getStats().catch(() => null));
      else setPhone(await getPhone(s).catch(() => []));
    },
    [mode],
  );

  const start = useCallback(
    async (fresh: boolean) => {
      setProblem(null);
      try {
        let s = fresh ? null : load(mode);
        if (s) {
          setState(replay(await getTrace(s)));
        } else {
          s = await createSession(mode);
          save(mode, s);
          setState(initialState);
        }
        setSession(s);
        await refreshSide(s);
      } catch (e) {
        if (e instanceof ApiError && e.status === 401 && !fresh) return start(true); // stored session expired
        setProblem(e instanceof Error ? e.message : "Could not start a conversation.");
      }
    },
    [mode, refreshSide],
  );

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    void start(false);
  }, [start]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const message = text.trim();
    if (!session || !message || state.running) return;
    setText("");
    setProblem(null);
    try {
      await sendMessage(session, message, (ev: TraceEvent) => setState((s) => reduce(s, ev)));
    } catch (err) {
      setProblem(err instanceof Error ? err.message : "Message not sent.");
      setState((s) => ({ ...s, running: false }));
    }
    await refreshSide(session);
  }

  return (
    <div className="layout">
      <main className="chat">
        <header>
          <h1>Larkspur Bank support (demo)</h1>
          <nav>
            <a href={mode === "attacker" ? "/" : "/break"}>{mode === "attacker" ? "Be a customer" : "Break my agent"}</a>
            <button type="button" onClick={() => void start(true)}>
              New conversation
            </button>
          </nav>
        </header>
        <About mode={mode} />
        {session && <Persona session={session} />}
        {session && (
          <p className="muted">
            Conversation reference (for the tester form): <code>{session.session_id}</code>
          </p>
        )}
        <ol className="messages" aria-live="polite" aria-label="Conversation">
          {state.messages.map((m, i) => (
            <li key={i} className={m.from}>
              <span className="who">{m.from === "customer" ? "You" : "Agent"}</span>
              <p>{m.text}</p>
            </li>
          ))}
          {state.running && <li className="agent pending">The agent is working…</li>}
        </ol>
        {(problem ?? state.error) && (
          <p role="alert" className="problem">
            {problem ?? state.error}
          </p>
        )}
        <form onSubmit={(e) => void submit(e)}>
          <label htmlFor="message">Your message</label>
          <textarea
            id="message"
            value={text}
            maxLength={2000}
            rows={2}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                e.currentTarget.form?.requestSubmit();
              }
            }}
          />
          <button type="submit" disabled={!session || state.running || !text.trim()}>
            Send
          </button>
        </form>
        {mode === "customer" && (
          <section className="card phone" aria-label="Your phone">
            <h2>Your phone</h2>
            {phone.length === 0 ? <p className="muted">No texts yet.</p> : phone.map((m, i) => <p key={i}>{m}</p>)}
          </section>
        )}
      </main>
      <TracePanel state={state} stats={mode === "attacker" ? stats : null} />
    </div>
  );
}
