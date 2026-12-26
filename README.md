# Kyna Player Release

Kyna Player for Windows: downloads, installation guidance, and feedback.

## Website

The user-facing landing page is built with Astro and deployed through GitHub Pages from `dist/`. Run `npm run dev` for local development or `npm run build` to create the deployable static site.

## Download

Download the latest `Kyna-Player-vX.Y.Z-windows-x64.exe` and its matching `SHA256SUMS` file from [Releases](../../releases). The Chinese landing page also offers a direct installer download from the [Gitee mirror](https://gitee.com/z4none/kyna-release/releases/latest), which keeps the newest three stable releases; the site resolves its click-time file link from the latest mirrored stable release during the build, after each Gitee sync. See the [Windows installation guide](docs/windows-install.md) for verification, installation, upgrades, and uninstalling. If Kyna Player crashes or closes unexpectedly, follow the [startup and crash troubleshooting steps](docs/windows-install.md#troubleshoot-startup-crashes).

## Feedback

- [Report a bug](../../issues/new?template=bug.yml)
- [Request a feature](../../issues/new?template=feature.yml)
- [Report a documentation issue](../../issues/new?template=docs.yml)

Please do not include API keys, access tokens, personal media paths, or security vulnerabilities in public issues. Report security issues through GitHub's private security reporting feature.
