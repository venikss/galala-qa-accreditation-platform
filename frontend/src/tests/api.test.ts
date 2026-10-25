import { beforeEach, describe, expect, it, vi } from "vitest";

const axiosMocks = vi.hoisted(() => ({
  post: vi.fn(),
  get: vi.fn(),
}));

vi.mock("axios", () => ({
  default: {
    create: vi.fn(() => ({ post: axiosMocks.post, get: axiosMocks.get })),
    isAxiosError: (error: unknown) => Boolean((error as { isAxiosError?: boolean })?.isAxiosError),
  },
}));

import { createDefaultState } from "../types/course";
import { ApiValidationError, generateDocument } from "../utils/api";
import { supportingUploadFieldName } from "../utils/supportingDocuments";

describe("generateDocument", () => {
  beforeEach(() => {
    axiosMocks.post.mockReset();
    axiosMocks.get.mockReset();
  });

  it("posts to generation endpoints without double-prefixing /api", async () => {
    axiosMocks.post.mockResolvedValue({
      data: new Blob(["ok"]),
      headers: { "content-disposition": 'attachment; filename="Algorithms.docx"' },
    });

    const result = await generateDocument("/generate/course-spec", createDefaultState());

    expect(axiosMocks.post).toHaveBeenCalledWith(
      "/generate/course-spec",
      expect.any(FormData),
      expect.objectContaining({ responseType: "blob" }),
    );
    expect(result.filename).toBe("Algorithms.docx");
  });

  it("turns structured 422 payloads into ApiValidationError instances", async () => {
    axiosMocks.post.mockRejectedValue({
      isAxiosError: true,
      response: {
        status: 422,
        data: {
          detail: {
            errors: ["Course Name is required."],
            issues: [
              {
                key: "course-info.course_name",
                message: "Course Name is required.",
                tab: "/course-info",
                labelKey: "courseInfo",
                severity: "blocking",
                documentKeys: ["course-spec", "all"],
              },
            ],
          },
        },
      },
    });

    try {
      await generateDocument("/generate/course-spec", createDefaultState());
      throw new Error("Expected validation error");
    } catch (error) {
      expect(error).toBeInstanceOf(ApiValidationError);
      expect(error).toMatchObject({
        name: "ApiValidationError",
        message: "Course Name is required.",
        issues: [
          expect.objectContaining({
            tab: "/course-info",
            labelKey: "courseInfo",
          }),
        ],
      });
    }
  });

  it("appends grouped supporting uploads when provided", async () => {
    axiosMocks.post.mockResolvedValue({
      data: new Blob(["ok"]),
      headers: { "content-disposition": 'attachment; filename="Algorithms.zip"' },
    });

    const cvFile = new File(["cv"], "cv.pdf", { type: "application/pdf" });
    const examFile = new File(["exam"], "exam.docx", {
      type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    });

    await generateDocument("/generate/all", createDefaultState(), null, {
      curriculum_vitae: [cvFile],
      past_exams: [examFile],
    });

    const submittedForm = axiosMocks.post.mock.calls[0][1] as FormData;
    const entries = Array.from(submittedForm.entries());

    expect(entries).toEqual(
      expect.arrayContaining([
        [supportingUploadFieldName("curriculum_vitae"), cvFile],
        [supportingUploadFieldName("past_exams"), examFile],
      ]),
    );
  });
});
