import { describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import UploadDropzone from "../components/UploadDropzone";
import RequirementTable from "../components/RequirementTable";
import { mockResult } from "../mock";

describe("UploadDropzone", () => {
  it("renders file-select and analyze buttons", () => {
    render(<UploadDropzone onAnalyze={vi.fn()} loading={false} />);
    expect(screen.getAllByRole("button", { name: /dosya/i }).length).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: /analiz/i })).toBeInTheDocument();
  });

  it("shows progress label when loading", () => {
    render(<UploadDropzone onAnalyze={vi.fn()} loading progressLabel="Puanlama yapılıyor" />);
    expect(screen.getAllByText(/puanlama yapılıyor/i).length).toBeGreaterThan(0);
  });
});

describe("RequirementTable", () => {
  it("renders rows from mock data and filters to criticals", () => {
    render(<RequirementTable requirements={mockResult.requirements} onSelect={vi.fn()} />);

    expect(screen.getByText("VII.vi")).toBeInTheDocument();
    expect(screen.getByText("I.i")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /kritikler/i }));
    expect(screen.getByText("VII.vi")).toBeInTheDocument();
    expect(screen.queryByText("I.i")).not.toBeInTheDocument();
  });

  it("filters by search text", () => {
    render(<RequirementTable requirements={mockResult.requirements} onSelect={vi.fn()} />);
    const search = screen.getByRole("textbox");
    fireEvent.change(search, { target: { value: "rampadan" } });
    expect(screen.getByText("VII.vi")).toBeInTheDocument();
    expect(screen.queryByText("I.i")).not.toBeInTheDocument();
  });

  it("calls onSelect when a row action is clicked", () => {
    const onSelect = vi.fn();
    render(<RequirementTable requirements={mockResult.requirements} onSelect={onSelect} />);
    // Türkçe "İncele" düğmesi (regex /i ile İ eşleşmediğinden tam string ile).
    const buttons = screen.getAllByRole("button").filter((b) => b.textContent?.includes("ncele"));
    expect(buttons.length).toBeGreaterThan(0);
    fireEvent.click(buttons[0]);
    expect(onSelect).toHaveBeenCalled();
  });
});
