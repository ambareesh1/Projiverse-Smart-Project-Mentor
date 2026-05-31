export interface GitHubUrlValidationResult {
  valid: boolean;
  normalizedUrl?: string;
  repoName?: string;
  error?: string;
}

const GITHUB_URL_PATTERN =
  /^https?:\/\/(?:www\.)?github\.com\/([a-zA-Z0-9._-]+)\/([a-zA-Z0-9._-]+)\/?(?:\.git)?(?:\/.*)?$/;

export function validateGitHubUrl(input: string): GitHubUrlValidationResult {
  const trimmed = input.trim();
  if (!trimmed) {
    return { valid: false, error: "Please enter a GitHub repository URL." };
  }

  const match = trimmed.match(GITHUB_URL_PATTERN);
  if (!match) {
    return {
      valid: false,
      error: "Enter a valid public GitHub URL like https://github.com/username/repository",
    };
  }

  const [, owner, repo] = match;
  const repoName = repo.replace(/\.git$/, "");
  const normalizedUrl = `https://github.com/${owner}/${repoName}`;

  return {
    valid: true,
    normalizedUrl,
    repoName: repoName.replace(/[-_]/g, " "),
  };
}

export function titleFromGitHubUrl(input: string): string {
  const result = validateGitHubUrl(input);
  return result.repoName ?? "GitHub Project";
}
