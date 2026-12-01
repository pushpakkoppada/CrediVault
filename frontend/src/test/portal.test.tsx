import { act, fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axios, { AxiosError } from "axios";
import { MemoryRouter } from "react-router-dom";
import { expect, it, vi } from "vitest";
import { App } from "../App";

function visit(path = "/login") {
  return render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>);
}
function portal() {
  sessionStorage.setItem("credivault.intro.v2.completed", "yes");
  return visit("/login");
}
const intro = () => screen.getByLabelText("CrediVault shield and vault logo reveal");
const heading = () => screen.getByRole("heading", { name: "Portal sign-in" });

it("plays the supplied media and enters the portal on its actual end", () => {
  vi.useFakeTimers();
  visit();
  expect(intro().getAttribute("src")).toBe("./brand/credivault-intro.mp4");
  expect((intro() as HTMLVideoElement).muted).toBe(false);
  expect(document.querySelector(".intro-progress")).toBeNull();
  fireEvent.ended(intro());
  act(() => vi.advanceTimersByTime(201));
  expect(heading()).toBeTruthy();
  expect(sessionStorage.getItem("credivault.intro.v2.completed")).toBe("yes");
});

it("remembers only a completed intro on reload", () => {
  vi.useFakeTimers();
  const initial = visit("/login");
  expect(screen.queryByRole("button", { name: /skip/i })).toBeNull();
  fireEvent.ended(intro());
  act(() => vi.advanceTimersByTime(201));
  initial.unmount();
  visit("/login");
  expect(heading()).toBeTruthy();
});

it("plays the intro with reduced motion and permits an explicit replay", () => {
  vi.useFakeTimers();
  vi.stubGlobal("matchMedia", () => ({ matches: true }));
  visit("/login");
  fireEvent.ended(intro());
  act(() => vi.advanceTimersByTime(1));
  fireEvent.click(screen.getByRole("button", { name: /replay intro/i }));
  expect(screen.queryByRole("button", { name: /mute|sound/i })).toBeNull();
  expect((intro() as HTMLVideoElement).muted).toBe(false);
});

it("offers retry after a media error and keeps sign-in gated", () => {
  vi.useFakeTimers();
  visit();
  fireEvent.error(intro());
  act(() => vi.advanceTimersByTime(12000));
  expect(screen.getByRole("button", { name: "Retry playback" })).toBeTruthy();
  expect(sessionStorage.getItem("credivault.intro.v2.completed")).toBeNull();
});

it("allows a user gesture when autoplay is refused", async () => {
  vi.mocked(HTMLMediaElement.prototype.play).mockRejectedValueOnce(new DOMException("Denied", "NotAllowedError"));
  visit();
  fireEvent.click(await screen.findByRole("button", { name: "Play introduction" }));
  expect(HTMLMediaElement.prototype.play).toHaveBeenCalledTimes(2);
  expect(intro()).toBeTruthy();
});

it("offers retry after a stalled stream", () => {
  vi.useFakeTimers();
  visit();
  act(() => vi.advanceTimersByTime(10001));
  expect(screen.getByRole("button", { name: "Retry playback" })).toBeTruthy();
  expect(intro()).toBeTruthy();
});

it("completes playback with storage unavailable", () => {
  vi.useFakeTimers();
  vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error("Blocked"); });
  vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error("Blocked"); });
  visit();
  fireEvent.ended(intro());
  act(() => vi.advanceTimersByTime(201));
  expect(heading()).toBeTruthy();
});

it("switches sign-in roles without offering preview access", async () => {
  const user = userEvent.setup();
  portal();
  expect(screen.getByPlaceholderText("Registered email address")).toBeTruthy();
  expect(screen.queryByRole("button", { name: /preview.*access/i })).toBeNull();
  expect(screen.queryByRole("button", { name: /open (applicant|staff) portal/i })).toBeNull();
  await user.click(screen.getByLabelText("Staff", { exact: true }));
  expect(screen.getByPlaceholderText("Staff email address")).toBeTruthy();
  expect(screen.queryByRole("button", { name: /preview.*access/i })).toBeNull();
  expect(screen.getByRole("button", { name: "Sign in" }).matches(":disabled")).toBe(false);
});

it("opens help, handles native cancellation, and returns focus to its trigger", async () => {
  const user = userEvent.setup();
  portal();
  const trigger = screen.getByRole("button", { name: "Help" });
  await user.click(trigger);
  fireEvent(screen.getByRole("dialog"), new Event("cancel", { bubbles: true, cancelable: true }));
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(document.activeElement).toBe(trigger);
});

it("answers document questions and shows only the applicant's category and status", async () => {
  const get = vi.spyOn(axios, "get").mockResolvedValue({ data: [
    { loan_category: "education", status: "in_review", applicant_email: "private@example.com" },
  ] });
  const user = userEvent.setup();
  visit("/");
  await user.click(screen.getByRole("button", { name: "CrediMate" }));
  const chat = within(screen.getByRole("dialog", { name: "CrediMate" }));
  await user.type(chat.getByRole("textbox"), "What documents do I need for an education loan?");
  await user.click(chat.getByRole("button", { name: "Send question" }));
  expect(chat.getByRole("status").textContent).toContain("Admission, enrollment or fee documents");
  expect(get).not.toHaveBeenCalled();
  await user.click(chat.getByRole("button", { name: "Check my application status" }));
  expect(await chat.findByText("Education Loan — In review")).toBeTruthy();
  expect(get).toHaveBeenCalledWith("/api/v1/applications/mine", { timeout: 8000 });
  expect(chat.queryByText(/private@example.com/)).toBeNull();
});

it("asks users to sign in when application status access is denied", async () => {
  const error = new AxiosError();
  error.status = 401;
  error.response = { status: 401 } as NonNullable<AxiosError["response"]>;
  vi.spyOn(axios, "get").mockRejectedValue(error);
  const user = userEvent.setup();
  visit("/");
  await user.click(screen.getByRole("button", { name: "CrediMate" }));
  const chat = within(screen.getByRole("dialog", { name: "CrediMate" }));
  await user.click(chat.getByRole("button", { name: "Check my application status" }));
  expect(await chat.findByText(/Sign in as an applicant/)).toBeTruthy();
  expect(chat.queryByRole("link", { name: "View my applications" })).toBeNull();
});
