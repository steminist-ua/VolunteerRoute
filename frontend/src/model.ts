import { offlineCalculate } from "./offline.mjs";
import demoGraph from "../../data/fixtures/demo.json";
export type Point = { name: string; address: string; lat: number; lon: number; note?: string };
export type Variant = {
  km: number; minutes: number; signal_count: number; surface_coverage: number; signal_coverage: number;
  surface_penalty: number | null; cost: number; shape: [number, number][];
  lines?: [number, number][][]; delta_km: number; delta_minutes: number; recommended: boolean; legs: { km: number; minutes: number }[];
};
export type Result = {
  points: Point[]; weights: number[]; normalized: number[]; variants: Variant[];
  source: string; method: string; notice: string; demo: boolean; profile: string;
  calculation_id?: string; saved_id?: string; selected?: number;
};
export type Draft = Pick<Result, "points" | "weights" | "profile">;
export type User = { id: string; email: string; name: string; role: string; profile: string; status: string };
export type Item = { id: string; title: string; created: string; profile: string; payload: Result };
export const profiles: Record<string, { name: string; weights: number[] }> = {
  short: { name: "Найкоротший", weights: [100, 0, 0, 0] },
  fast: { name: "Найшвидший", weights: [0, 100, 0, 0] },
  comfort: { name: "Комфортний", weights: [15, 20, 50, 15] },
  balanced: { name: "Збалансований", weights: [25, 25, 25, 25] },
  volunteer: { name: "Волонтерська доставка", weights: [25, 40, 25, 10] },
  custom: { name: "Користувацький", weights: [25, 25, 25, 25] },
};
export const scenarios: Record<string, Point[]> = {
  city: [
    { name: "Залізничний вокзал", address: "Вокзальна площа, Дніпро", lat: 48.4657, lon: 34.9858 },
    { name: "Історичний музей", address: "просп. Дмитра Яворницького, Дніпро", lat: 48.4498, lon: 35.0457 },
    { name: "Південний вокзал", address: "Лоцманський узвіз, Дніпро", lat: 48.4244, lon: 35.0769 },
  ],
  region: [
    { name: "Залізничний вокзал", address: "Кам’янське", lat: 48.5125, lon: 34.6021 },
    { name: "Залізничний вокзал", address: "Дніпро", lat: 48.4657, lon: 34.9858 },
    { name: "Історичний музей", address: "Дніпро", lat: 48.4498, lon: 35.0457 },
  ],
};
export const cityNames = [
  {name: "Київ", lat: 50.4501, lon: 30.5234}, {name: "Дніпро", lat: 48.4647, lon: 35.0462},
  {name: "Львів", lat: 49.8397, lon: 24.0297}, {name: "Харків", lat: 49.9935, lon: 36.2304},
  {name: "Одеса", lat: 46.4825, lon: 30.7233}, {name: "Кам’янське", lat: 48.5113, lon: 34.6021},
  {name: "Запоріжжя", lat: 47.8388, lon: 35.1396}, {name: "Полтава", lat: 49.5883, lon: 34.5514},
];
export const blankPoint = (): Point => ({ name: "", address: "", lat: NaN, lon: NaN });
export const draftKey = "volunteer-route-draft";
export const routePath = () => location.hash.slice(1).split("?")[0] || "/";
export const go = (path: string) => { location.hash = path; };
export const validPoint = (p: Point) => p.name.trim().length > 0 && Number.isFinite(p.lat) && Number.isFinite(p.lon);
export const format = (v: number, digits = 1) => new Intl.NumberFormat("uk-UA", { maximumFractionDigits: digits }).format(v);
export const minutes = (v: number) => v >= 60 ? `${Math.floor(v / 60)} год ${Math.floor(v % 60)} хв` : `${Math.round(v)} хв`;
export const colors = ["#245d49", "#bc8850", "#596bd3", "#a56583"];
const base = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");
const tokenKey = "volunteer-route-session";
export const offline = import.meta.env.VITE_OFFLINE_DEMO === "1";
export const token = () => sessionStorage.getItem(tokenKey);
export function setToken(value: string | null) {
  if (value) sessionStorage.setItem(tokenKey, value);
  else sessionStorage.removeItem(tokenKey);
}
export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  if (offline) {
    if (path==="/demo/calculate") return offlineCalculate(JSON.parse(String(init?.body)),demoGraph) as T;
    throw new Error("Ця дія потребує сервера. У цьому файлі доступні навчальний планувальник і аналітика.");
  }
  const auth = token();
  const response = await fetch(base + "/api/v1" + path, {
    ...init,
    headers: { ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...(auth ? { Authorization: "Bearer " + auth } : {}), ...init?.headers },
  }).catch(error => {
    if (init?.signal?.aborted) throw error;
    throw new Error("Не вдалося під’єднатися до сервера. Перевірте з’єднання.");
  });
  if (!response.ok) {
    const problem = await response.json().catch(() => ({}));
    throw new Error(problem.detail || "Сервіс тимчасово недоступний. Спробуйте ще раз.");
  }
  return (response.headers.get("content-type")?.includes("text/csv") ? await response.text() : await response.json()) as T;
}
export const json = (method: string, body?: unknown) => ({ method, ...(body ? { body: JSON.stringify(body) } : {}) });
export const err = (e: unknown) => e instanceof Error ? e.message : "Не вдалося виконати дію.";
export function download(name: string, content: unknown) {
  const url=URL.createObjectURL(new Blob([typeof content==="string"?content:JSON.stringify(content,null,2)]));
  const a=document.createElement("a"); a.href=url; a.download=name; a.click();
  setTimeout(()=>URL.revokeObjectURL(url), 1000);
}
