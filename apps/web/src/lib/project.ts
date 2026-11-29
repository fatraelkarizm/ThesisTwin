// Proyek aktif disimpan di browser (belum ada akun mahasiswa). Dipakai halaman Unggah & Ruang Kerja.
export const PROJECT_KEY = "thesistwin.projectId";
// Topbar sudah ter-mount saat proyek dibuat/diganti di halaman Unggah; event ini memberitahunya.
export const PROJECT_EVENT = "thesistwin:project";

export function savedProjectId(): string | null {
  return typeof window === "undefined" ? null : window.localStorage.getItem(PROJECT_KEY);
}

export function saveProjectId(id: string | null) {
  if (id) window.localStorage.setItem(PROJECT_KEY, id);
  else window.localStorage.removeItem(PROJECT_KEY);
  window.dispatchEvent(new Event(PROJECT_EVENT));
}

// Kunci akses per proyek (diberikan API sekali saat proyek dibuat). Disimpan di browser ini saja.
const TOKENS_KEY = "thesistwin.projectTokens";

function readTokens(): Record<string, string> {
  if (typeof window === "undefined") return {};
  try {
    const parsed: unknown = JSON.parse(window.localStorage.getItem(TOKENS_KEY) ?? "{}");
    return parsed && typeof parsed === "object" ? (parsed as Record<string, string>) : {};
  } catch {
    return {};
  }
}

export function saveProjectToken(projectId: string, token: string | null) {
  const tokens = readTokens();
  if (token) tokens[projectId] = token;
  else delete tokens[projectId];
  window.localStorage.setItem(TOKENS_KEY, JSON.stringify(tokens));
}

/** Nilai header X-Project-Token: semua kunci proyek di browser ini, dipisah koma. */
export function projectTokenHeader(): Record<string, string> {
  const values = Object.values(readTokens());
  return values.length ? { "X-Project-Token": values.join(",") } : {};
}
