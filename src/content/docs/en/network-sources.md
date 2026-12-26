---
title: "Network Sources & Online Playlists"
description: "Add and manage M3U/M3U8 network sources, channel groups and search, HTTP proxy and auto-refresh, plus HTTP(S) stream stats."
order: 4
group: "Tools & Settings"
---

# 🌐 Network Sources & Online Playlists

Save remote M3U/M3U8 playlists or local M3U/M3U8 files as network sources, browse grouped channels in the sidebar, and switch live streams at any time.

---

## 🚪 Open the Network Sources Panel

![Network Sources panel (screenshot placeholder)](/assets/images/docs/network-sources-panel.png)

- The playlist sidebar now has a function rail on its left with **Playlist**, **Network sources** and **History**.
- Selecting **Network sources** opens the panel on the right. With no sources yet it shows "Add a playlist URL or local M3U file."
- The panel header holds the source picker ("Choose source" or the active source name) and the **Refresh** button.

---

## ➕ Add and Edit Sources

![Add / Edit source dialog (screenshot placeholder)](/assets/images/docs/network-source-editor.png)

1. Open the source picker at the top of the panel and select **New** to open the **Add source** dialog.
2. **Source name (optional)**: leave blank to derive a name from the file name or URL.
3. **Playlist address**:
   - Remote source: paste an `http://` or `https://` M3U/M3U8 URL (for example `https://example.com/playlist.m3u`).
   - Local file: select **Browse…** and pick a local `.m3u` / `.m3u8` file; select **Use URL** to switch back to a URL.
4. Set the proxy switches and **Auto-refresh (hours)** as needed (see below).
5. Select **Save**. Invalid input shows "Enter an HTTP or HTTPS playlist URL." or "Choose a local M3U or M3U8 file."

- Each playlist address is stored once: adding an address that already exists reuses that source.
- Select a source in the source list to make it active; the active source is checked.
- The "⋯" (**Manage source**) menu on each row offers **Edit** and **Delete**; deleting asks "Remove this source?" first.
- With no sources the list shows "No online sources"; **Back** returns to the Network sources panel.

---

## 📺 Channels, Groups and Search

- Channel titles come from the M3U `#EXTINF` entries; `group-title`, `tvg-id` and `tvg-logo` are read as well.
- When channels have groups, a group picker appears next to the search box with **All groups**, each group and **Ungrouped**.
- Type in the search box to filter channels by name; an empty result shows "No matching channels".
- Logos are loaded from the network and cached on disk (reused for 7 days); a default icon is shown when loading fails.
- Select any channel to play it; come back to **Network sources** to switch to another channel.

---

## 🔄 Refresh and Auto-Refresh

- **Refresh** at the top right reloads the active source. While loading, the panel shows "Loading online playlist…" and the current channel list stays visible.
- **Auto-refresh (hours)** in the source dialog reloads automatically; enter an integer from 0 to 8760, or leave it blank / 0 to turn auto-refresh off (off by default).
- Auto-refresh applies to remote sources only; local files are never auto-refreshed.
- A failed refresh waits one refresh interval before retrying.
- When a refresh fails the panel shows "Could not load the online playlist." with **Retry**, while the previously cached list is kept.
- An invalid interval shows "Enter a whole number from 0 to 8760."

---

## 🔐 Proxy Settings

![Settings > Network: HTTP proxy address (screenshot placeholder)](/assets/images/docs/network-proxy-settings.png)

- Open **Settings → Network** and fill in **HTTP proxy address** as `host:port` (for example `127.0.0.1:7890`). The address is validated on save and shows "Enter a valid HTTP proxy address in host:port format." when invalid. Leave it blank to use the default connection; the setting is used only by sources with proxy enabled.
- Each source has two independent switches in its dialog:
  - **Use proxy to load the M3U/M3U8 playlist** (on by default for remote sources): fetch the playlist through the proxy above.
  - **Use proxy to play HTTP(S) streams** (off by default): play this source's HTTP(S) streams through the proxy above.

| Switch | Proxy address | Behavior |
| :--- | :--- | :--- |
| On | Filled | Uses the configured HTTP proxy |
| On | Blank | Uses the default connection |
| Off | — | Connects directly without a proxy |

---

## 📊 Network Stats Overlay

![Network read rate and stream input buffer (screenshot placeholder)](/assets/images/docs/network-stream-stats.png)

- While an HTTP(S) stream is playing, press <kbd>Tab</kbd> to show the statistics overlay: live **Network read rate** and **Stream input buffer** charts plus the current buffer fill.
- The charts only sample HTTP/HTTPS sources; local files and cast mode are not sampled.

---

## 🕘 History and Open URL

- **History** in the sidebar rail keeps recently played items (up to 500). Local files are recorded when playback starts and keep their resume position.
- Use **Remove from recent files** on a row to delete it, or **Clear recent** at the top right to clear the list.
- **Open URL** in the player's open menu still accepts HTTP(S), HLS, RTSP and RTMP/RTMPS addresses; live sources cannot seek precisely or resume. Its dialog lists recent URLs, where you can delete one entry or select **Clear history**.
- On the first start after upgrading, existing M3U/M3U8 entries from the Open URL history are imported as network sources automatically.

---

## ⚠️ Limits and Troubleshooting

- A playlist holds up to 2,000 channels; larger playlists fail to load and offer **Retry**.
- Cached playlists and channel logos are limited to about 2 MB each; oversized files are ignored.
- Sources, playlist caches and logos live under `online-sources/` in the app data directory; removing a source also clears its cache.
- If loading fails, check that the playlist URL opens in a browser, whether it needs a proxy, and that the **Use proxy to load the M3U/M3U8 playlist** switch matches the proxy address.

---

## 🔗 Related Pages

- [Playlist & File Management](../playlist/): local playlists, M3U8 export and history.
- [Preferences & Troubleshooting](../settings/): settings center and common questions.
