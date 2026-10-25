import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { CourseDataProvider, useCourseData } from "../context/CourseDataContext";
import CourseReportPage from "../pages/CourseReportPage";

function Harness() {
  const { state, updateValue } = useCourseData();

  return (
    <>
      <button
        type="button"
        onClick={() => {
          updateValue(["clos", 0, "clo_code"], "CLO1");
          updateValue(["clos", 0, "clo_text"], "Explain intelligent agents.");
          updateValue(["clos", 1, "clo_code"], "CLO2");
          updateValue(["clos", 1, "clo_text"], "Compare search strategies.");
        }}
      >
        Seed CLOs
      </button>
      <div data-testid="selected-clos">{state.course_report.assessments[0].clo_indexes.join(",")}</div>
      <CourseReportPage />
    </>
  );
}

describe("CourseReportPage", () => {
  it("lets users select measured CLOs with normal checkbox clicks", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter initialEntries={["/report"]}>
        <CourseDataProvider>
          <Harness />
        </CourseDataProvider>
      </MemoryRouter>,
    );

    await user.click(screen.getByRole("button", { name: /seed clos/i }));

    const clo1 = screen.getAllByLabelText(/CLO1 - Explain intelligent agents\./i)[0];
    const clo2 = screen.getAllByLabelText(/CLO2 - Compare search strategies\./i)[0];

    await user.click(clo1);
    expect(screen.getByTestId("selected-clos")).toHaveTextContent("0");

    await user.click(clo2);
    expect(screen.getByTestId("selected-clos")).toHaveTextContent("0,1");

    await user.click(clo1);
    expect(screen.getByTestId("selected-clos")).toHaveTextContent("1");
  });
});
