import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { CourseDataProvider } from "../context/CourseDataContext";
import { SupportingDocumentsProvider } from "../context/SupportingDocumentsContext";
import SupportingDocumentsPage from "../pages/SupportingDocumentsPage";

describe("SupportingDocumentsPage", () => {
  it("accepts multiple uploads per folder and lets users remove files", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter initialEntries={["/supporting-documents"]}>
        <CourseDataProvider>
          <SupportingDocumentsProvider>
            <SupportingDocumentsPage />
          </SupportingDocumentsProvider>
        </CourseDataProvider>
      </MemoryRouter>,
    );

    const input = document.getElementById("supporting_curriculum_vitae") as HTMLInputElement;
    const cvOne = new File(["one"], "cv-one.pdf", { type: "application/pdf" });
    const cvTwo = new File(["two"], "cv-two.pdf", { type: "application/pdf" });

    await user.upload(input, [cvOne, cvTwo]);

    expect(screen.getByText("cv-one.pdf")).toBeInTheDocument();
    expect(screen.getByText("cv-two.pdf")).toBeInTheDocument();

    await user.click(screen.getAllByRole("button", { name: "Remove" })[0]);

    expect(screen.queryByText("cv-one.pdf")).not.toBeInTheDocument();
    expect(screen.getByText("cv-two.pdf")).toBeInTheDocument();
  });
});
