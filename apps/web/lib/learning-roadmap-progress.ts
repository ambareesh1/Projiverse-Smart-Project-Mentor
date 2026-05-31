const STORAGE_PREFIX = "projiverse-learning-progress";

export function getRoadmapProgressStorageKey(projectId: string): string {
  return `${STORAGE_PREFIX}:${projectId}`;
}

export function loadUnderstoodStepKeys(projectId: string): Set<string> {
  if (typeof window === "undefined") return new Set();
  try {
    const raw = window.localStorage.getItem(getRoadmapProgressStorageKey(projectId));
    if (!raw) return new Set();
    const parsed = JSON.parse(raw) as string[];
    return new Set(Array.isArray(parsed) ? parsed : []);
  } catch {
    return new Set();
  }
}

export function saveUnderstoodStepKeys(projectId: string, stepKeys: Set<string>): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(
    getRoadmapProgressStorageKey(projectId),
    JSON.stringify(Array.from(stepKeys)),
  );
}

export function toggleUnderstoodStep(
  projectId: string,
  stepKey: string,
  understood: boolean,
): Set<string> {
  const next = loadUnderstoodStepKeys(projectId);
  if (understood) {
    next.add(stepKey);
  } else {
    next.delete(stepKey);
  }
  saveUnderstoodStepKeys(projectId, next);
  return next;
}
