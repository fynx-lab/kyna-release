---
title: "Playlist & File Management"
description: "Playlist management, M3U8 export, folder batch scanning, and playback history."
order: 3
group: "Tools & Settings"
---

# 📑 Playlist & File Management

Effortlessly manage large collections of TV dramas, anime series, and music tracks.

---

## ➕ Playlist Operations & Export

![Playlist Sidebar](/assets/images/docs/player-playlist.png)

- **Open Playlist**
  Click the `📑 Playlist` button on the control bar to open the sidebar; the rail on its left switches between Playlist, Network sources, History and Cloud drives.
- **Sorting & Search**
  Use the toolbar sort menu to reorder by name (ascending or descending) or creation time (oldest or newest first). The search box filters the list live while keeping play, select, and delete actions mapped to the correct item.
- **Cached Covers**
  Playlist rows show cached video cover thumbnails; long-video covers and sprite sheets are generated in the background while paused and reused.
- **Save & Export**
  Export playlists as universal UTF-8 `.m3u8` files with relative paths that stay valid when moved.
- **Online Lists**
  For remote or local M3U/M3U8 playlists use network sources; see [Network Sources & Online Playlists](../network-sources/).

---

## 📁 Smart Batch Folder Scanning

![Folder Batch Scanning](/assets/images/docs/drag-files-and-folder.png)

Dragging a TV series folder into the player brings up the import dialog:
- **Recursive Scan**: Traverses all subdirectories to collect audio and video files.
- **Smart Filtering**: Automatically filters out poster images, `.nfo` metadata, and cache files.
- **Natural Number Sorting**: Orders episodes cleanly from `Ep 1` → `Ep 2` → `Ep 10`.

---

## 🕒 Recent History & Resume

- **History Entry**: Open **History** on the sidebar rail to view recently played items (up to 500). Local files are recorded when playback starts.
- **Playback Resume**: Keeps the last playback position for instant, seamless resuming.
- **File Management**: Remove single entries with **Remove from recent files**, or clear the list with **Clear recent** at the top right.
