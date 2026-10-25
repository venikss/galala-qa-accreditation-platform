import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { CourseDataProvider, useCourseData } from "../context/CourseDataContext";

function Harness() {
  const { state, updateValue } = useCourseData();

  return (
    <div>
      <button
        type="button"
        onClick={() => updateValue(["schedule", 0, "topic"], "Algorithm analysis")}
      >
        Set Schedule
      </button>
      <button
        type="button"
        onClick={() => updateValue(["assessment_topics", 0, "source_week"], 1)}
      >
        Link Assessed Topic
      </button>
      <button
        type="button"
        onClick={() => updateValue(["teaching_method_headers", 6], "Workshops")}
      >
        Set Custom Header
      </button>
      <div data-testid="topic-title">{state.assessment_matrix[0].topic_title}</div>
      <div data-testid="custom-header">{state.teaching_method_headers[6]}</div>
    </div>
  );
}

describe("CourseDataProvider", () => {
  it("updates nested reducer paths for manual topic selection and custom headers", async () => {
    const user = userEvent.setup();
    render(
      <CourseDataProvider>
        <Harness />
      </CourseDataProvider>,
    );

    await user.click(screen.getByText("Set Schedule"));
    await user.click(screen.getByText("Link Assessed Topic"));
    await user.click(screen.getByText("Set Custom Header"));

    expect(screen.getByTestId("topic-title")).toHaveTextContent("Algorithm analysis");
    expect(screen.getByTestId("custom-header")).toHaveTextContent("Workshops");
  });
});
