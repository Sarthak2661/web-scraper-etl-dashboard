const API_URL = process.env.SKILLSYNC_API_URL ?? "http://127.0.0.1:8000";

export async function apiGet<T>(path: string): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    cache: "no-store",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`SkillSync API returned ${response.status} for ${path}`);
  }
  return response.json() as Promise<T>;
}

export async function apiGetSafe<T>(path: string, fallback: T): Promise<T> {
  try {
    return await apiGet<T>(path);
  } catch {
    return fallback;
  }
}

export type ApiResult<T> = { data: T; error: string | null };

export async function apiGetResult<T>(path: string, fallback: T): Promise<ApiResult<T>> {
  try {
    return { data: await apiGet<T>(path), error: null };
  } catch (caught) {
    return {
      data: fallback,
      error: caught instanceof Error ? caught.message : "The data request failed.",
    };
  }
}
