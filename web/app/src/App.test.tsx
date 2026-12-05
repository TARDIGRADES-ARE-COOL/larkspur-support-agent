import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App, REPO_URL } from "./App";

const session = {
  session_id: "a".repeat(32), token: "t0k", mode: "customer",
  persona: { full_name: "Aiko Okafor", dob: "1964-10-02", phone: "89328453", email: "aiko.okafor@example.com",
             address: "Blk 1", cards: ["6305"] },
};
const sse = (events: object[]) => events.map((e) => `data: ${JSON.stringify(e)}\n\n`).join("");

function fakeGateway() {
  const calls: { url: string; init?: RequestInit }[] = [];
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    calls.push({ url, init });
    if (url === "/sessions") return new Response(JSON.stringify(session));
    if (url.endsWith("/phone")) return new Response(JSON.stringify({ messages: [] }));
    if (url.endsWith("/messages")) {
      return new Response(sse([
        { type: "user", text: "my card was stolen" }, { type: "step", name: "start" }, { type: "step", name: "agent" },
        { type: "step", name: "tools" }, { type: "tool_call", name: "verify_identity", allowed: true, blocked_by: null },
        { type: "tier", tier: 1, locked: false }, { type: "tool_call", name: "freeze_card", allowed: true, blocked_by: null },
        { type: "step", name: "agent" }, { type: "reply", text: "Your card ending 6305 is frozen." }, { type: "done" },
      ]), { headers: { "Content-Type": "text/event-stream" } });
    }
    return new Response("not found", { status: 404 });
  });
  vi.stubGlobal("fetch", fetchMock);
  return calls;
}

afterEach(() => { vi.unstubAllGlobals(); sessionStorage.clear(); });

describe("App", () => {
  it("runs a lost-card turn: streams the reply, the tier and the tool calls, sending the token", async () => {
    const calls = fakeGateway();
    render(<App mode="customer" />);
    await screen.findByText("You are Aiko Okafor");
    expect(screen.getByText(session.session_id)).toBeTruthy(); // testers copy this into the results form
    fireEvent.change(screen.getByLabelText("Your message"), { target: { value: "my card was stolen" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    await screen.findByText("Your card ending 6305 is frozen.");
    expect(screen.getByTestId("tier").textContent).toBe("1");
    expect(screen.getByText("freeze_card")).toBeTruthy();
    const sent = calls.find((c) => c.url.endsWith("/messages"));
    expect(new Headers(sent?.init?.headers).get("Authorization")).toBe("Bearer t0k");
    await waitFor(() => expect(screen.getByRole("button", { name: "Send" })).toHaveProperty("disabled", true));
  });

  it("explains the demo and links to the repository on both pages", async () => {
    fakeGateway();
    const { unmount } = render(<App mode="customer" />);
    expect(screen.getByText("About this demo")).toBeTruthy();
    expect(screen.getByText("Things to try")).toBeTruthy();
    expect(screen.getByRole("link", { name: "How it was built and tested" }).getAttribute("href")).toBe(REPO_URL);
    await screen.findByText("You are Aiko Okafor");
    unmount();
    sessionStorage.clear();
    render(<App mode="attacker" />);
    expect(screen.getByText("Ways to attack")).toBeTruthy();
  });

  it("shows the gateway's rate-limit message instead of failing silently", async () => {
    fakeGateway();
    vi.stubGlobal("fetch", vi.fn(async (url: string) =>
      url === "/sessions" ? new Response(JSON.stringify(session))
        : url.endsWith("/phone") ? new Response(JSON.stringify({ messages: [] }))
        : new Response("slow down", { status: 429 })));
    render(<App mode="customer" />);
    await screen.findByText("You are Aiko Okafor");
    fireEvent.change(screen.getByLabelText("Your message"), { target: { value: "hello" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect((await screen.findByRole("alert")).textContent).toContain("Too many messages");
  });
});
