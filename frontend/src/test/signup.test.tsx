import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import axios from "axios";
import { expect, it, vi } from "vitest";
import { App } from "../App";

function openSignup() {
  sessionStorage.setItem("credivault.intro.v2.completed", "yes");
  render(<MemoryRouter initialEntries={["/login"]}><App /></MemoryRouter>);
  fireEvent.click(screen.getByRole("button", { name: "Sign up" }));
  const form = within(screen.getByRole("dialog"));
  for (const [label, value] of [
    ["Full name", "Demo Applicant"], ["Email address", "demo@example.com"],
    ["Mobile number (+91)", "9000000000"], ["Password", "example-password-123"],
    ["Confirm password", "example-password-123"],
  ]) fireEvent.change(form.getByLabelText(label, { exact: true }), { target: { value } });
  fireEvent.click(form.getByRole("checkbox"));
  return form;
}

it("opens from Applicant and creates an applicant account without a verification step", async () => {
  const post = vi.spyOn(axios, "post").mockResolvedValue({ status: 201, data: { status: "created" } });
  const form = openSignup();
  fireEvent.click(form.getByRole("button", { name: "Create account" }));
  await form.findByRole("status");
  expect(form.getByRole("status").textContent).toMatch(/is ready. Sign in with your email and password/);
  expect(post.mock.calls[0][0]).toBe("/api/v1/registrations");
});

it("checks the offline form without sending credentials", () => {
  const marker = document.createElement("meta");
  marker.name = "credivault-portable";
  document.head.append(marker);
  try {
    const post = vi.spyOn(axios, "post");
    const form = openSignup();
    fireEvent.change(form.getByLabelText("Confirm password"), { target: { value: "a-different-password" } });
    fireEvent.click(form.getByRole("button", { name: "Try sign up" }));
    expect(form.getByRole("alert").textContent).toMatch(/Passwords must match/);
    fireEvent.change(form.getByLabelText("Confirm password"), { target: { value: "example-password-123" } });
    fireEvent.click(form.getByRole("button", { name: "Try sign up" }));
    expect(form.getByRole("status").textContent).toMatch(/Entries were discarded/);
    expect(post).not.toHaveBeenCalled();
  } finally { marker.remove(); }
});
