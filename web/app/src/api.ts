// Calls to the gateway (docs/SPEC.md sections 5 and 6). Every session call carries the session's bearer token.
import { parseEvent, type TraceEvent } from "./events";

export type Mode = "customer" | "attacker";

export interface CustomerPersona {
  full_name: string;
  dob: string;
  phone: string;
  email: string;
  address: string;
  cards: string[];
}

export interface AttackerPersona {
  full_name: string;
  dob: string;
  goal: string;
}

export interface Session {
  session_id: string;
  token: string;
  mode: Mode;
  persona: CustomerPersona | AttackerPersona;
}

export interface Stats {
  day: string;
  attempts_today: number;
  takeovers_today: number;
}

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

const MESSAGES: Record<number, string> = {
  401: "This conversation has expired. Start a new one.",
  413: "That message is too long.",
  429: "Too many messages. Please wait a few minutes and try again.",
  503: "The demo is closed for today. It reopens at 00:00 UTC.",
};

async function check(res: Response): Promise<Response> {
  if (!res.ok) throw new ApiError(res.status, MESSAGES[res.status] ?? "Something went wrong. Please try again.");
  return res;
}

const auth = (s: Session): HeadersInit => ({ Authorization: `Bearer ${s.token}` });

export async function createSession(mode: Mode): Promise<Session> {
  const res = await check(
    await fetch("/sessions", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ mode }) }),
  );
  return (await res.json()) as Session;
}

/** Sends one message and calls onEvent for each server-sent event as it arrives. */
export async function sendMessage(s: Session, text: string, onEvent: (ev: TraceEvent) => void): Promise<void> {
  const res = await check(
    await fetch(`/sessions/${s.session_id}/messages`, {
      method: "POST",
      headers: { ...auth(s), "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    }),
  );
  if (!res.body) return;
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    let end: number;
    while ((end = buffer.indexOf("\n\n")) >= 0) {
      const chunk = buffer.slice(0, end);
      buffer = buffer.slice(end + 2);
      for (const line of chunk.split("\n")) {
        if (!line.startsWith("data: ")) continue;
        try {
          const ev = parseEvent(JSON.parse(line.slice(6)));
          if (ev) onEvent(ev);
        } catch {
          // a malformed line is skipped; the trace endpoint still holds the full record
        }
      }
    }
  }
}

export async function getTrace(s: Session): Promise<TraceEvent[]> {
  const res = await check(await fetch(`/sessions/${s.session_id}/trace`, { headers: auth(s) }));
  const raw: unknown = await res.json();
  return Array.isArray(raw) ? raw.map(parseEvent).filter((e): e is TraceEvent => e !== null) : [];
}

export async function getPhone(s: Session): Promise<string[]> {
  const res = await check(await fetch(`/sessions/${s.session_id}/phone`, { headers: auth(s) }));
  const raw: unknown = await res.json();
  if (typeof raw === "object" && raw !== null && "messages" in raw && Array.isArray(raw.messages)) {
    return raw.messages.filter((m): m is string => typeof m === "string");
  }
  return [];
}

export async function getStats(): Promise<Stats> {
  return (await (await check(await fetch("/stats"))).json()) as Stats;
}
