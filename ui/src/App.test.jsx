import { afterEach, expect, test, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "./App.jsx";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

function setupFetch() {
  const fetchMock = vi.fn(async (url, options) => {
    if (url === "/api/ready") return { ok: true, json: async () => ({ boots: 1 }) };
    if (url === "/api/boots") return { ok: true, json: async () => [{ id: "BOOT-001", name: "Trail Boot" }] };
    if (url === "/api/boots/BOOT-001/gallery") return { ok: true, json: async () => [{ view: "side_left", url: "/images/side.png" }, { view: "sole", url: "/images/sole.png" }] };
    if (url.startsWith("/images/")) return { ok: true, blob: async () => new Blob(["photo"], { type: "image/png" }) };
    if (url === "/api/search") return { ok: true, json: async () => ({ answer: "Here are your matches.", results: [] }) };
    throw new Error(`Unexpected request: ${url} ${options?.method || "GET"}`);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

test("sends selected catalog views and valid filters to search", async () => {
  const fetchMock = setupFetch();
  const user = userEvent.setup();
  render(<App />);
  await screen.findByRole("option", { name: /BOOT-001/ });
  await user.selectOptions(screen.getByLabelText("Catalog boot"), "BOOT-001");
  await screen.findByLabelText("side left");
  await user.click(screen.getByLabelText("sole"));
  await user.selectOptions(screen.getByLabelText("Category"), "western");
  await user.selectOptions(screen.getByLabelText("Waterproof"), "no");
  await user.type(screen.getByRole("spinbutton", { name: "Maximum price" }), "120");
  await user.click(screen.getByRole("button", { name: /Find my boots/ }));

  await screen.findByText("Here are your matches.");
  const [, request] = fetchMock.mock.calls.find(([url]) => url === "/api/search");
  expect(JSON.parse(request.body)).toMatchObject({
    query: "", image_base64: "cGhvdG8=", images_base64: ["cGhvdG8="],
    mode: "auto", top_k: 8, filters: { category: "western", waterproof: false, max_price: 120 },
  });
});

test("uploads photos and surfaces backend errors", async () => {
  const fetchMock = setupFetch();
  fetchMock.mockImplementation(async (url) => {
    if (url === "/api/ready") return { ok: true, json: async () => ({ boots: 0 }) };
    if (url === "/api/boots") return { ok: true, json: async () => [] };
    if (url === "/api/search") return { ok: false, status: 422, text: async () => JSON.stringify({ detail: "Bad image #1" }) };
    throw new Error(`Unexpected request: ${url}`);
  });
  const user = userEvent.setup();
  render(<App />);
  await user.upload(screen.getByLabelText(/Choose photos to upload/), new File(["photo"], "boot.png", { type: "image/png" }));
  await screen.findByAltText("Selected: boot.png");
  await user.click(screen.getByRole("button", { name: /Find my boots/ }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Bad image #1");
  const [, request] = fetchMock.mock.calls.find(([url]) => url === "/api/search");
  expect(JSON.parse(request.body)).toMatchObject({ image_base64: "cGhvdG8=", images_base64: [] });
});

test("requires a query or photo before calling search", async () => {
  const fetchMock = setupFetch();
  const user = userEvent.setup();
  render(<App />);
  await waitFor(() => expect(screen.getByText("1 boot to explore")).toBeInTheDocument());
  await user.click(screen.getByRole("button", { name: /Find my boots/ }));
  expect(screen.getByRole("alert")).toHaveTextContent("Enter a description or add at least one photo");
  expect(fetchMock.mock.calls.some(([url]) => url === "/api/search")).toBe(false);
});
