const STORAGE_PREFIX = "projiverse-viva-progress";

export function getVivaProgressStorageKey(projectId: string): string {
  return `${STORAGE_PREFIX}:${projectId}`;
}

export function loadPracticedQuestionKeys(projectId: string): Set<string> {
  if (typeof window === "undefined") return new Set();
  try {
    const raw = window.localStorage.getItem(getVivaProgressStorageKey(projectId));
    if (!raw) return new Set();
    const parsed = JSON.parse(raw) as string[];
    return new Set(Array.isArray(parsed) ? parsed : []);
  } catch {
    return new Set();
  }
}

export function savePracticedQuestionKeys(projectId: string, keys: Set<string>): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(
    getVivaProgressStorageKey(projectId),
    JSON.stringify(Array.from(keys)),
  );
}

export function togglePracticedQuestion(
  projectId: string,
  questionKey: string,
  practiced: boolean,
): Set<string> {
  const next = loadPracticedQuestionKeys(projectId);
  if (practiced) {
    next.add(questionKey);
  } else {
    next.delete(questionKey);
  }
  savePracticedQuestionKeys(projectId, next);
  return next;
}
