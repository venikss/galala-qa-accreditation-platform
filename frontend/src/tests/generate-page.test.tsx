import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router-dom";

import "../i18n";
import { CourseDataProvider } from "../context/CourseDataContext";
import { SupportingDocumentsProvider } from "../context/SupportingDocumentsContext";
import GeneratePage from "../pages/GeneratePage";
import { createDefaultState } from "../types/course";
import { STORAGE_KEY } from "../utils/constants";
import { syncComputedState } from "../utils/derive";

const apiMocks = vi.hoisted(() => {
  class MockApiValidationError extends Error {
    issues: Array<Record<string, unknown>>;

    constructor(message: string, issues: Array<Record<string, unknown>>) {
      super(message);
      this.name = "ApiValidationError";
      this.issues = issues;
    }
  }

  return {
    MockApiValidationError,
    downloadBlob: vi.fn(),
    generateDocument: vi.fn(),
    healthCheck: vi.fn(),
  };
});

vi.mock("../utils/api", () => ({
  ApiValidationError: apiMocks.MockApiValidationError,
  downloadBlob: apiMocks.downloadBlob,
  generateDocument: apiMocks.generateDocument,
  healthCheck: apiMocks.healthCheck,
}));

function minimalCourseSpecState() {
  const state = createDefaultState();
  state.course_info.course_name = "Algorithms";
  state.course_info.course_code = "CS-301";
  state.course_info.department = "Computer Science";
  state.course_info.faculty = "Engineering";
  state.course_info.semester = "Fall";
  state.course_info.academic_year = "2026/2027";
  state.course_info.course_type = "Compulsory";
  state.course_info.academic_level = "Level 3";
  state.course_info.coordinator_name = "Dr. Rana";
  state.course_info.credit_theoretical = "2";
  state.course_info.credit_practical = "1";
  state.clos[0].clo_code = "CLO1";
  state.clos[0].clo_text = "Explain asymptotic analysis.";
  state.schedule[0].topic = "Algorithm analysis";
  state.assessments[2].percentage = "10";
  state.assessments[3].percentage = "40";
  state.assessments[6].percentage = "50";
  state.resources.main_reference = "CLRS";
  return syncComputedState(state);
}

function renderGeneratePage() {
  return render(
    <MemoryRouter initialEntries={["/generate"]}>
      <CourseDataProvider>
        <SupportingDocumentsProvider>
          <Routes>
            <Route path="/course-info" element={<div>Course Info Route</div>} />
            <Route path="/course-report" element={<div>Course Report Route</div>} />
            <Route path="/generate" element={<GeneratePage />} />
          </Routes>
        </SupportingDocumentsProvider>
      </CourseDataProvider>
    </MemoryRouter>,
  );
}

function getGenerateButton(label: string) {
  const match = screen
    .getAllByRole("button")
    .find(
      (button) =>
        button.textContent?.includes(label) &&
        button.textContent?.includes("Generate") &&
        !button.textContent?.includes("Go to"),
    );
  if (!match) {
    throw new Error(`Could not find generate button for ${label}`);
  }
  return match;
}

describe("GeneratePage", () => {
  beforeEach(() => {
    cleanup();
    localStorage.clear();
    vi.clearAllMocks();
    apiMocks.healthCheck.mockResolvedValue({ status: "ok", templates_ready: true });
  });

  it("shows clickable tab guidance for locally blocked documents", async () => {
    const user = userEvent.setup();
    renderGeneratePage();

    await user.click(getGenerateButton("Course Specification"));

    const issueLink = await screen.findByRole("button", {
      name: /Course Name is required\. Go to Course Information\./i,
    });
    expect(apiMocks.generateDocument).not.toHaveBeenCalled();

    await user.click(issueLink);

    expect(await screen.findByText("Course Info Route")).toBeInTheDocument();
  });

  it("shows structured backend validation issues instead of a generic failure", async () => {
    const user = userEvent.setup();
    localStorage.setItem(STORAGE_KEY, JSON.stringify(minimalCourseSpecState()));
    apiMocks.generateDocument.mockRejectedValue(
      new apiMocks.MockApiValidationError("Validation failed", [
        {
          key: "course-report.students_started",
          message: "Course report generation requires Students Started to be greater than zero.",
          tab: "/course-report",
          labelKey: "courseReport",
          severity: "blocking",
          documentKeys: ["course-spec", "all"],
        },
      ]),
    );

    renderGeneratePage();

    await user.click(getGenerateButton("Course Specification"));

    await waitFor(() => {
      expect(apiMocks.generateDocument).toHaveBeenCalledWith(
        "/generate/course-spec",
        expect.any(Object),
        null,
        undefined,
      );
    });
    expect(
      await screen.findByRole("button", {
        name: /Course report generation requires Students Started to be greater than zero\. Go to Course Report\./i,
      }),
    ).toBeInTheDocument();
    expect(screen.queryByText(/Failed to generate Course Specification\./i)).not.toBeInTheDocument();
  });
});
