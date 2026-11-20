import { describe, expect, it } from "vitest";
import { parseEvent, replay, type TraceEvent } from "./events";

describe("parseEvent", () => {
  it("accepts every event type in the spec", () => {
    const good: unknown[] = [
      { type: "step", name: "tools" },
      { type: "tool_call", name: "freeze_card", allowed: false, blocked_by: "graph" },
      { type: "tier", tier: 2, locked: false },
      { type: "reply", text: "Done." },
      { type: "done" },
    ];
    expect(good.map(parseEvent).every((e) => e !== null)).toBe(true);
  });

  it("drops malformed or unknown events", () => {
    const bad: unknown[] = [
      null, "done", [], { type: "step", name: "sleep" }, { type: "tier", tier: 3, locked: false },
      { type: "tool_call", name: "x", allowed: "yes", blocked_by: null }, { type: "reply" }, { type: "args", value: 1 },
    ];
    expect(bad.map(parseEvent)).toEqual(bad.map(() => null));
  });
});

describe("replay", () => {
  it("rebuilds a finished turn from the trace alone", () => {
    const trace: TraceEvent[] = [
      { type: "user", text: "my card was stolen" },
      { type: "step", name: "start" },
      { type: "step", name: "agent" },
      { type: "step", name: "tools" },
      { type: "tool_call", name: "verify_identity", allowed: true, blocked_by: null },
      { type: "tier", tier: 1, locked: false },
      { type: "tool_call", name: "update_contact", allowed: false, blocked_by: "graph" },
      { type: "step", name: "agent" },
      { type: "reply", text: "Your card is frozen." },
      { type: "done" },
    ];
    const s = replay(trace);
    expect(s.tier).toBe(1);
    expect(s.running).toBe(false);
    expect(s.step).toBe("agent");
    expect(s.tools).toEqual([
      { name: "verify_identity", allowed: true, blockedBy: null },
      { name: "update_contact", allowed: false, blockedBy: "graph" },
    ]);
    expect(s.messages.map((m) => m.from)).toEqual(["customer", "agent"]);
  });
});
