import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it } from "vitest";

import SearchableCombobox from "../components/SearchableCombobox";

function Harness() {
  const [value, setValue] = useState("");

  return (
    <>
      <SearchableCombobox
        label="Academic Program"
        value={value}
        options={[
          { value: "Computer Science Program", label: "Computer Science Program" },
          { value: "Artificial Intelligence Engineering Program", label: "Artificial Intelligence Engineering Program" },
        ]}
        onChange={setValue}
        placeholder="Choose a program"
      />
      <div data-testid="selected-value">{value}</div>
    </>
  );
}

describe("SearchableCombobox", () => {
  it("filters, selects, and then reopens the full list for reselection", async () => {
    const user = userEvent.setup();
    render(<Harness />);

    const input = screen.getByRole("combobox", { name: /academic program/i });
    await user.click(input);
    await user.type(input, "artificial");

    await user.click(screen.getByRole("option", { name: /Artificial Intelligence Engineering Program/i }));
    expect(screen.getByTestId("selected-value")).toHaveTextContent("Artificial Intelligence Engineering Program");

    await user.click(input);

    expect(screen.getByRole("option", { name: /Computer Science Program/i })).toBeInTheDocument();
    expect(screen.getByRole("option", { name: /Artificial Intelligence Engineering Program/i })).toBeInTheDocument();
  });
});
