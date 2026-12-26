export const GITEE_LATEST_RELEASE_API =
  'https://gitee.com/api/v5/repos/z4none/kyna-release/releases/latest';

const STABLE_TAG = /^v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/;
const GITEE_HOST = 'gitee.com';

type FetchLike = typeof fetch;

export interface GiteeDownloadOptions {
  fetchImpl?: FetchLike;
  timeoutMs?: number;
}

function expectedInstallerName(tag: string): string {
  return `Kyna-Player-${tag}-windows-x64.exe`;
}

/**
 * Pick the Windows installer download URL from a Gitee release payload.
 * Returns undefined unless the release and asset exactly match the published
 * Kyna Player naming scheme, so a malformed response cannot corrupt the link.
 */
export function selectGiteeInstallerUrl(release: unknown): string | undefined {
  if (typeof release !== 'object' || release === null) return undefined;
  const { tag_name: tag, assets } = release as { tag_name?: unknown; assets?: unknown };
  if (typeof tag !== 'string' || !STABLE_TAG.test(tag) || !Array.isArray(assets)) return undefined;

  const installerName = expectedInstallerName(tag);
  const asset = assets.find(
    (item): item is { name: string; browser_download_url: string } =>
      typeof item === 'object' &&
      item !== null &&
      (item as { name?: unknown }).name === installerName &&
      typeof (item as { browser_download_url?: unknown }).browser_download_url === 'string',
  );
  if (!asset) return undefined;

  let url: URL;
  try {
    url = new URL(asset.browser_download_url);
  } catch {
    return undefined;
  }

  const expectedPath = `/z4none/kyna-release/releases/download/${tag}/${installerName}`;
  if (url.protocol !== 'https:' || url.hostname !== GITEE_HOST || url.port !== '') return undefined;
  if (url.username !== '' || url.password !== '') return undefined;
  if (url.pathname !== expectedPath) return undefined;

  url.search = '';
  url.hash = '';
  return url.href;
}

let cachedDownload: Promise<string | undefined> | undefined;

/**
 * Resolve the latest mirrored Gitee installer at build time. Gitee serves the
 * release download URL with `Content-Disposition: attachment`, so visitors
 * receive the .exe directly instead of landing on the release page.
 */
export function resolveGiteeInstallerUrl(options: GiteeDownloadOptions = {}): Promise<string | undefined> {
  if (!cachedDownload) {
    cachedDownload = fetchLatestGiteeInstallerUrl(options).catch((error: unknown) => {
      console.warn(`[gitee-download] falling back to the configured direct download URL: ${String(error)}`);
      return undefined;
    });
  }
  return cachedDownload;
}

async function fetchLatestGiteeInstallerUrl(options: GiteeDownloadOptions): Promise<string | undefined> {
  const fetchImpl = options.fetchImpl ?? fetch;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), options.timeoutMs ?? 8000);

  try {
    const response = await fetchImpl(GITEE_LATEST_RELEASE_API, {
      headers: { Accept: 'application/json', 'User-Agent': 'kyna-release-site-build' },
      signal: controller.signal,
    });
    if (!response.ok) {
      console.warn(`[gitee-download] latest release request returned HTTP ${response.status}`);
      return undefined;
    }
    const url = selectGiteeInstallerUrl(await response.json());
    if (!url) console.warn('[gitee-download] latest release has no expected Windows installer asset');
    return url;
  } finally {
    clearTimeout(timer);
  }
}
