import assert from 'node:assert/strict';
import test from 'node:test';

import { resolveGiteeInstallerUrl, selectGiteeInstallerUrl } from '../src/lib/gitee-download.ts';

const installer = 'https://gitee.com/z4none/kyna-release/releases/download/v0.2.18/Kyna-Player-v0.2.18-windows-x64.exe';

function release(overrides = {}) {
  return {
    tag_name: 'v0.2.18',
    assets: [
      { name: 'kyna-update-manifest.json', browser_download_url: 'https://gitee.com/z4none/kyna-release/releases/download/v0.2.18/kyna-update-manifest.json' },
      { name: 'Kyna-Player-v0.2.18-windows-x64.exe', browser_download_url: installer },
      { name: 'SHA256SUMS', browser_download_url: 'https://gitee.com/z4none/kyna-release/releases/download/v0.2.18/SHA256SUMS' },
    ],
    ...overrides,
  };
}

test('selects the exact versioned Windows installer direct download URL', () => {
  assert.equal(selectGiteeInstallerUrl(release()), installer);
});

test('rejects prereleases and malformed tags', () => {
  assert.equal(selectGiteeInstallerUrl(release({ tag_name: 'v0.2.18-beta' })), undefined);
  assert.equal(selectGiteeInstallerUrl(release({ tag_name: '../v0.2.18' })), undefined);
});

test('rejects mismatched or unsafe asset URLs', () => {
  assert.equal(
    selectGiteeInstallerUrl(
      release({
        assets: [{ name: 'Kyna-Player-v0.2.18-windows-x64.exe', browser_download_url: 'https://example.com/Kyna-Player-v0.2.18-windows-x64.exe' }],
      }),
    ),
    undefined,
  );
  assert.equal(
    selectGiteeInstallerUrl(
      release({
        assets: [{ name: 'Kyna-Player-v0.2.18-windows-x64.exe', browser_download_url: installer.replace('v0.2.18', 'v0.2.17') }],
      }),
    ),
    undefined,
  );
});

test('resolves the latest mirrored installer from the Gitee API payload', async () => {
  const url = await resolveGiteeInstallerUrl({
    fetchImpl: async () => new Response(JSON.stringify(release()), {
      status: 200,
      headers: { 'Content-Type': 'application/json' },
    }),
  });
  assert.equal(url, installer);
});
