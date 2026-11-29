import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { RejectControl } from "@/components/domain/RejectControl";
import type { NoteOut, TopicThreadOut } from "@/lib/api";
import { copy } from "@/lib/copy";
import { TopicThread } from "./TopicThread";

const note = (over: Partial<NoteOut>): NoteOut => ({
  id: 1,
  author: "student",
  kind: "note",
  text: "Tujuan ada di subbab Sasaran.",
  version_no: 1,
  ai_generated: false,
  at: "2026-11-29T00:00:00Z",
  ...over,
});

const thread: TopicThreadOut = {
  topic: { id: "T-1", rule_id: "R-RQ-OBJ", title: "Rumusan masalah belum disertai tujuan" },
  notes: [
    note({ id: 1, author: "system", kind: "event", text: "Temuan ini muncul pertama kali di v1." }),
    note({ id: 2 }),
  ],
};

const mocks = vi.hoisted(() => ({
  topic: vi.fn(),
  sharedTopic: vi.fn(),
  addNote: vi.fn(),
  sharedNote: vi.fn(),
  explain: vi.fn(),
}));

vi.mock("@/lib/api", async (orig) => ({ ...(await orig<typeof import("@/lib/api")>()), api: mocks }));

beforeEach(() => {
  Object.values(mocks).forEach((m) => m.mockReset());
  mocks.topic.mockResolvedValue(thread);
  mocks.sharedTopic.mockResolvedValue(thread);
});

describe("TopicThread", () => {
  it("memuat utas saat dibuka; peristiwa sistem dan catatan tampil berurutan", async () => {
    render(<TopicThread findingId="F-1" />);
    expect(mocks.topic).not.toHaveBeenCalled();
    await userEvent.click(screen.getByText(copy.topic.summary(0)));
    expect(await screen.findByText("Tujuan ada di subbab Sasaran.")).toBeInTheDocument();
    expect(screen.getByText("Temuan ini muncul pertama kali di v1.")).toBeInTheDocument();
    expect(mocks.topic).toHaveBeenCalledWith("F-1");
  });

  it("mahasiswa menyimpan catatan dan bisa meminta penjelasan AI yang berlabel", async () => {
    mocks.addNote.mockResolvedValue(note({ id: 3, text: "Akan saya diskusikan." }));
    mocks.explain.mockResolvedValue(
      note({ id: 4, author: "ai", kind: "explanation", ai_generated: true, text: "Penjelasan.\n• Apakah?" }),
    );
    render(<TopicThread findingId="F-1" />);
    await userEvent.click(screen.getByText(copy.topic.summary(0)));
    await userEvent.type(await screen.findByLabelText(copy.topic.placeholder), "Akan saya diskusikan.");
    await userEvent.click(screen.getByRole("button", { name: copy.topic.add }));
    expect(await screen.findByText("Akan saya diskusikan.")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: copy.topic.explain }));
    expect(await screen.findByText(/Penjelasan\./)).toBeInTheDocument();
    expect(screen.getByText(copy.aiLabel)).toBeInTheDocument();
  });

  it("dosen lewat tautan: memakai token, tanpa tombol penjelasan AI", async () => {
    render(<TopicThread findingId="F-1" token="tok" />);
    await userEvent.click(screen.getByText(copy.topic.summary(0)));
    await screen.findByText("Tujuan ada di subbab Sasaran.");
    expect(mocks.sharedTopic).toHaveBeenCalledWith("tok", "F-1");
    expect(screen.queryByRole("button", { name: copy.topic.explain })).not.toBeInTheDocument();
  });
});

describe("RejectControl", () => {
  it("menolak lewat kolom alasan; alasan kosong dikirim sebagai undefined", async () => {
    const onReject = vi.fn();
    render(<RejectControl onReject={onReject} />);
    await userEvent.click(screen.getByRole("button", { name: copy.reject }));
    expect(onReject).not.toHaveBeenCalled();
    await userEvent.type(screen.getByLabelText(copy.topic.rejectReason), "Sudah ada di Sasaran");
    await userEvent.click(screen.getByRole("button", { name: copy.topic.rejectConfirm }));
    expect(onReject).toHaveBeenCalledWith("Sudah ada di Sasaran");
  });
});
