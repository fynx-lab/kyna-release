---
title: "Cloud Drives & OpenList"
description: "Set up the OpenList engine, add cloud drive accounts, browse folders, and play cloud videos directly."
order: 4
group: "Tools & Settings"
---

# ☁️ Cloud Drives & OpenList

Kyna Player uses a local OpenList engine to browse cloud drive folders and play cloud videos directly without downloading them first. Kyna **does not bundle** OpenList: you can let Kyna download the pinned official build or select an existing `openlist.exe` on your PC.

---

## ⚙️ Set Up OpenList

![Settings → Cloud drives (screenshot placeholder)](/assets/images/docs/cloud-drives-settings.png)

1. Open **Settings → Cloud drives**.
2. Click **Download official OpenList**. Kyna downloads the pinned official build and verifies it; you can also click **Choose local openlist.exe** to use an existing copy.
3. Download and verification show progress and status; if it fails, check your network or configure a proxy and try again.
4. When ready, the page shows **Downloaded official build** or **Local executable** with its path, plus **Add cloud account** and **OpenList Admin** actions.
5. OpenList is an independent open-source project licensed under AGPL-3.0 and is not affiliated with Kyna Player. Kyna downloads the pinned official release only from the official release page and its mirrors.

> The first time you open the Cloud drives panel or admin page, Kyna starts the local OpenList engine (listening on the loopback interface only) and signs in to the admin page automatically.

---

## ➕ Add a Cloud Account

![Add cloud account (screenshot placeholder)](/assets/images/docs/cloud-account-setup.png)

Click **Settings → Cloud drives → Add cloud account**, or the **+** button at the top right of the Cloud drives sidebar:

1. Choose a provider from **Choose a cloud drive** (colored icon tiles).
2. Fill in **Name in the cloud drives list (optional)** and the provider credentials. Credential fields use password mode and never echo plain text.
3. Click **Add drive** to finish. If it fails, check that the credentials are valid, or open the OpenList admin page to inspect the drive status.

| Provider | Main credentials | Optional settings |
| :--- | :--- | :--- |
| **Aliyun Drive** | Refresh token (use **Get token from OpenList**) | Root folder ID |
| **Quark** | Browser cookie value | Root folder ID |
| **UC** | Browser cookie value | Root folder ID |
| **115 Open** | Refresh token and access token (use **Get token from OpenList**) | Root folder ID |
| **Google Drive** | Refresh token (use **Get token from OpenList**) | Root folder ID |
| **OneDrive** | Refresh token (use **Get token from OpenList**) | Root folder path |
| **S3** | Endpoint URL, bucket, access key ID, secret access key | Region, root folder path |
| **WebDAV** | Server address, username, password | Root folder path |

- Token authorization and renewal use the OpenList online API; cookie, S3, and WebDAV credentials stay in the local OpenList data directory and are sent only to the configured service or endpoint.
- When pasting a cookie, paste only the cookie value without the `Cookie:` header name.

---

## 🗂️ Browse Cloud Drives

![Cloud drives sidebar (screenshot placeholder)](/assets/images/docs/cloud-drives-panel.png)

- Click **Cloud drives** (cloud icon) on the left rail of the playlist sidebar to open the Cloud drives panel.
- The toolbar provides **Add cloud account**, **Refresh cloud folder**, and **OpenList settings** actions.
- Navigation uses breadcrumbs: click the home icon or the **Cloud drives** root to return to the root; use the breadcrumbs or Back button to move up from subfolders.
- Folders show only directories and supported video/audio files. Loading shows **Loading cloud folder…**; an empty folder shows **This folder is empty.**
- With no cloud drives yet, the panel shows **No cloud drives yet** with **Add cloud account** and **Open admin page** buttons.
- Playable rows show cover thumbnails. Covers and thumbnail sprite sheets are cached locally by media identity, so reopening does not fetch them again.
- The **⋯** menu (Manage cloud drive) on each row lets you **Edit** or **Delete** a drive. Deleting removes the drive configuration from Kyna and OpenList only; **files in the cloud account are not deleted**.

---

## ▶️ Play Cloud Videos

- Click any video or audio file in a cloud drive to play it; no local download step is needed.
- Cloud videos prefer the cloud HLS preview stream for faster startup and smoother seeking, and fall back to an OpenList signed original link when needed.
- All player controls remain available: progress bar and hover thumbnails, subtitles, audio tracks, playback speed, and loop modes. Fullscreen stays active when playback automatically advances to the next file.
- While resolving the source, the player shows **Resolving cloud playback URL…**; failures show **Could not play the cloud file** and keep the current folder open for retry.
- For OpenList-specific operations, use **OpenList settings** or **OpenList Admin**.

---

## 🌐 Proxy Settings

- Set an **HTTP proxy address** in **Settings → Network** using `host:port` (for example `127.0.0.1:7890`).
- **Settings → Cloud drives** provides two independent switches:
  - **Use HTTP proxy to download OpenList**: downloads the OpenList package through the configured proxy.
  - **Use HTTP proxy for cloud drive connections**: connects OpenList to cloud services through the configured proxy.
- The switches are independent: enable the first only if downloading fails, and check the second if loading or playing cloud files fails.

---

## 🗄️ Data Locations & Troubleshooting

- The OpenList engine and data live under `cloud-engine/` in the app data directory (for installed builds: `%LOCALAPPDATA%\Kyna\cloud-engine\`). Downloaded builds live at `cloud-engine/<version>/openlist.exe`; configuration and databases live in `cloud-engine/data/`.
- The OpenList engine log is `cloud-engine/engine.log`; Kyna logs are in `data/logs/` (or `data/` next to the executable in portable builds).
- Common issues:
  - **OpenList download fails**: check your network, configure a proxy under **Settings → Network**, enable **Use HTTP proxy to download OpenList**, and retry.
  - **Cloud folder fails or times out**: confirm OpenList is configured and starts correctly, then check whether **Use HTTP proxy for cloud drive connections** is needed.
  - **Adding an account fails**: verify that the refresh token, cookie, or keys are current and correct; some providers require extra authorization on the OpenList admin page.
  - **Playback fails**: edit the credentials from the cloud drive row menu, or open OpenList Admin and check the drive status.

---

## 🔗 Related Pages

- [Network Sources & Online Playlists](../network-sources/)
- [Playlist & File Management](../playlist/)
- [Preferences & Troubleshooting](../settings/)
