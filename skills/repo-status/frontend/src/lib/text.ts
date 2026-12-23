export const shortSha = (sha: string | null | undefined) => (sha ? sha.slice(0, 8) : null);

export const branchName = (ref: string | null | undefined) => ref?.replace(/^refs\/heads\//, '') ?? null;

/** Only https links leave the report; anything else is shown as text. */
export function safeHref(value: string | null | undefined): string | null {
  if (!value) return null;
  try {
    const url = new URL(value);
    return url.protocol === 'https:' && !url.username && !url.password ? url.href : null;
  } catch {
    return null;
  }
}

export const plural = (count: number, word: string, many = `${word}s`) => `${count} ${count === 1 ? word : many}`;
