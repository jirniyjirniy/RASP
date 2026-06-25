import { render } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import { MessageRow } from "./ChatInbox";

// Frontend security test for vulnerability #1 (stored XSS) — FIXED branch.
// The inbox must render the message body as escaped text, never as HTML.

const XSS = '<img src=x onerror="window.__xss=1">';

describe("ChatInbox message rendering (XSS fix)", () => {
  it("renders the body as escaped text (no element is created)", () => {
    const { container } = render(
      <MessageRow msg={{ sender: "customer", body: XSS }} />
    );
    expect(container.querySelector("img")).toBeNull();
  });

  it("shows the payload literally instead of executing it", () => {
    const { container } = render(
      <MessageRow msg={{ sender: "customer", body: XSS }} />
    );
    expect(container.textContent).toContain("<img");
  });
});