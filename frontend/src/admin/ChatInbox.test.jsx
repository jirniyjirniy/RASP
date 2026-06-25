import { render } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import { MessageRow } from "./ChatInbox";

// Frontend security test for vulnerability #1 (stored XSS).
// Proves the rendering difference between VULNERABLE and FIXED modes.

const XSS = '<img src=x onerror="window.__xss=1">';

describe("ChatInbox message rendering (XSS sink)", () => {
  it("VULNERABLE: injects the body as raw HTML (an <img> element appears)", () => {
    const { container } = render(
      <MessageRow msg={{ sender: "customer", body: XSS }} vulnerable={true} />
    );
    // The payload was parsed into a real DOM element -> XSS is possible.
    expect(container.querySelector("img")).toBeTruthy();
  });

  it("FIXED: escapes the body (no element created, shown as literal text)", () => {
    const { container } = render(
      <MessageRow msg={{ sender: "customer", body: XSS }} vulnerable={false} />
    );
    expect(container.querySelector("img")).toBeNull();
    expect(container.textContent).toContain("<img");
  });
});