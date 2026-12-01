import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { expect, it, vi } from "vitest";
import { CrediMate } from "../components/CrediMate";
import * as identification from "../content/documentIdentification";

it("identifies document headings and leaves ambiguous or unrecognized text unclassified", () => {
  expect(identification.identifyDocumentText("INCOME TAX DEPARTMENT\nPermanent Account Number")).toBe("PAN card");
  expect(identification.identifyDocumentText("Unique Identification Authority of India\nAadhaar")).toBe("Aadhaar card");
  expect(identification.identifyDocumentText("Election Commission of India\nElector's Photo Identity Card")).toBe("Voter ID card");
  expect(identification.identifyDocumentText("Aadhaar and PAN card")).toBeNull();
  expect(identification.identifyDocumentText("Government of India")).toBeNull();
});

it("returns only a label after reading a selected image", async () => {
  const identify = vi.spyOn(identification, "identifyDocumentImage").mockResolvedValue("PAN card");
  render(<MemoryRouter><CrediMate /></MemoryRouter>);
  fireEvent.click(screen.getByRole("button", { name: "CrediMate" }));
  const file = new File(["synthetic"], "private-example.png", { type: "image/png" });
  fireEvent.change(screen.getByLabelText("Document image"), { target: { files: [file] } });
  expect(await screen.findByText(/Likely document type: PAN card/)).toBeTruthy();
  expect(identify).toHaveBeenCalledWith(file);
  expect(screen.queryByText("private-example.png")).toBeNull();
});

it("answers how to get CrediVault Services and links to the services section", async () => {
  render(<MemoryRouter><CrediMate /></MemoryRouter>);
  fireEvent.click(screen.getByRole("button", { name: "CrediMate" }));
  fireEvent.change(screen.getByRole("textbox", { name: "Ask CrediMate" }), {
    target: { value: "how do i get credivault services" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Send question" }));
  expect(await screen.findByText(/On the homepage, choose Get CrediVault Services/)).toBeTruthy();
  expect(screen.getByRole("link", { name: "Explore CrediVault Services" }).getAttribute("href")).toBe("/");
});
