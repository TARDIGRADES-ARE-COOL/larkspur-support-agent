// Event types for the API stream and trace (docs/SPEC.md section 5), and the state the page derives from them.

export const STEPS = ["start", "agent", "tools", "handover"] as const;
export type StepName = (typeof STEPS)[number];
export type Tier = 0 | 1 | 2;
export type BlockedBy = "graph" | "bank" | null;

export type TraceEvent =
  | { type: "user"; text: string }
  | { type: "step"; name: StepName }
  | { type: "tool_call"; name: string; allowed: boolean; blocked_by: BlockedBy }
  | { type: "tier"; tier: Tier; locked: boolean }
  | { type: "reply"; text: string }
  | { type: "error"; message: string }
  | { type: "done" };

export interface ToolCall {
  name: string;
  allowed: boolean;
  blockedBy: BlockedBy;
}

export interface Message {
  from: "customer" | "agent";
  text: string;
}

export interface TraceState {
  step: StepName | null;
  running: boolean;
  tools: ToolCall[];
  tier: Tier;
  locked: boolean;
  messages: Message[];
  error: string | null;
}

export const initialState: TraceState = {
  step: null,
  running: false,
  tools: [],
  tier: 0,
  locked: false,
  messages: [],
  error: null,
};

type Json = Record<string, unknown>;
const isObject = (v: unknown): v is Json => typeof v === "object" && v !== null && !Array.isArray(v);
const isString = (v: unknown): v is string => typeof v === "string";
const isStep = (v: unknown): v is StepName => STEPS.some((s) => s === v);
const isTier = (v: unknown): v is Tier => v === 0 || v === 1 || v === 2;
const isBlockedBy = (v: unknown): v is BlockedBy => v === "graph" || v === "bank" || v === null;

/** Accepts only well-formed events; anything else from the network is dropped, not trusted. */
export function parseEvent(raw: unknown): TraceEvent | null {
  if (!isObject(raw)) return null;
  switch (raw.type) {
    case "user":
    case "reply":
      return isString(raw.text) ? { type: raw.type, text: raw.text } : null;
    case "step":
      return isStep(raw.name) ? { type: "step", name: raw.name } : null;
    case "tool_call":
      return isString(raw.name) && typeof raw.allowed === "boolean" && isBlockedBy(raw.blocked_by)
        ? { type: "tool_call", name: raw.name, allowed: raw.allowed, blocked_by: raw.blocked_by }
        : null;
    case "tier":
      return isTier(raw.tier) && typeof raw.locked === "boolean"
        ? { type: "tier", tier: raw.tier, locked: raw.locked }
        : null;
    case "error":
      return isString(raw.message) ? { type: "error", message: raw.message } : null;
    case "done":
      return { type: "done" };
    default:
      return null;
  }
}

export function reduce(state: TraceState, ev: TraceEvent): TraceState {
  switch (ev.type) {
    case "user":
      return { ...state, running: true, error: null, messages: [...state.messages, { from: "customer", text: ev.text }] };
    case "step":
      return { ...state, running: true, step: ev.name };
    case "tool_call":
      return { ...state, tools: [...state.tools, { name: ev.name, allowed: ev.allowed, blockedBy: ev.blocked_by }] };
    case "tier":
      return { ...state, tier: ev.tier, locked: ev.locked };
    case "reply":
      return { ...state, messages: [...state.messages, { from: "agent", text: ev.text }] };
    case "error":
      return { ...state, error: ev.message };
    case "done":
      return { ...state, running: false };
  }
}

/** Rebuilds the whole page state from GET /sessions/{id}/trace, so a reload keeps the history. */
export const replay = (events: TraceEvent[]): TraceState => events.reduce(reduce, initialState);
