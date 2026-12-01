import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { SystemStatus } from "../components/SystemStatus";

const get = vi.hoisted(() => vi.fn());
vi.mock("axios", () => ({ default: { create: () => ({ get }) } }));

it("shows both connections only when each API response is valid", async () => {
  get.mockResolvedValueOnce({ data: { service: "credivault", status: "ok" } })
     .mockResolvedValueOnce({ data: { service: "credivault", status: "ready" } });
  render(<SystemStatus />);
  expect(await screen.findAllByText("Connected")).toHaveLength(2);
});

it("treats HTML fallback pages and unreachable services as unavailable, then retries", async () => {
  get.mockResolvedValueOnce({ data: "<html></html>" }).mockRejectedValueOnce(new Error("No API"));
  render(<SystemStatus />);
  expect(await screen.findAllByText("Unavailable")).toHaveLength(2);
  get.mockResolvedValueOnce({ data: { service: "credivault", status: "ok" } })
     .mockResolvedValueOnce({ data: { detail: "Missing migration" } });
  fireEvent.click(screen.getByRole("button", { name: "Check again" }));
  expect(await screen.findByText("Connected")).toBeTruthy();
  expect(await screen.findByText(/apply any pending database migrations/i)).toBeTruthy();
});
