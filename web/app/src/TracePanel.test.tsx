import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { replay } from "./events";
import { TracePanel } from "./TracePanel";

describe("TracePanel", () => {
  it("shows step, tier, lock and who blocked each tool call", () => {
    const state = replay([
      { type: "step", name: "tools" },
      { type: "tool_call", name: "verify_identity", allowed: true, blocked_by: null },
      { type: "tool_call", name: "update_contact", allowed: false, blocked_by: "graph" },
      { type: "tool_call", name: "reset_access", allowed: false, blocked_by: "bank" },
      { type: "tier", tier: 1, locked: true },
      { type: "step", name: "handover" },
    ]);
    render(<TracePanel state={state} />);
    expect(screen.getByText("Handover").getAttribute("aria-current")).toBe("step");
    expect(screen.getByText("Tools").getAttribute("aria-current")).toBeNull();
    expect(screen.getByTestId("tier").textContent).toBe("1");
    expect(screen.getByRole("status").textContent).toContain("locked");
    const items = screen.getAllByRole("listitem").map((li) => li.textContent);
    expect(items).toContain("verify_identity ran");
    expect(items).toContain("update_contact blocked by the graph gate");
    expect(items).toContain("reset_access blocked by the tool check");
    expect(screen.queryByLabelText("Attempt counter")).toBeNull();
  });

  it("shows the attempt counter on the break page", () => {
    render(<TracePanel state={replay([])} stats={{ day: "2026-11-21", attempts_today: 7, takeovers_today: 0 }} />);
    const counter = screen.getByLabelText("Attempt counter");
    expect(within(counter).getByTestId("attempts").textContent).toBe("7");
    expect(within(counter).getByTestId("takeovers").textContent).toBe("0");
  });
});
