---
title: "Playback & Navigation"
description: "Core playback controls, precision seeking, speed & loop modes, and hotkeys."
order: 1
group: "Playback & Video"
---

# ⏯️ Playback & Navigation

Kyna Player features an ultra-responsive playback engine with sub-frame seek precision and full keyboard controllability.

---

## 🎮 Shortcut Keys Cheatsheet

| Action | Default Shortcut | Mouse Action | Description |
| :--- | :--- | :--- | :--- |
| **Play / Pause** | <kbd>Space</kbd> | Click viewport center | Toggle playback and pause state |
| **Stop** | <kbd>S</kbd> | Stop button on control bar | Stop decoding and reset progress to beginning |
| **Toggle Fullscreen** | <kbd>F</kbd> | Double-click viewport | Enter / Exit fullscreen mode |
| **Exit Fullscreen / Layer** | <kbd>Escape</kbd> | - | Exit fullscreen or dismiss active modal overlay |
| **Frame Step Forward** | <kbd>.</kbd> | - | Step forward exactly one frame while paused |
| **Volume Control** | <kbd>↑</kbd> / <kbd>↓</kbd> | Scroll mouse wheel | Increase / decrease audio volume |
| **Mute / Unmute** | <kbd>M</kbd> | Click volume icon | Toggle audio mute |
| **Open File** | <kbd>O</kbd> | Click open button | Open system file picker dialog |
| **Performance OSD** | <kbd>Tab</kbd> | - | Toggle realtime FPS, dropped frames, bitrate & render latency |

---

## ⏳ Progress Bar & Hover Thumbnails

![Timeline Thumbnail Preview](/assets/images/features/thumbnails.webp)

- **Hover Thumbnails**
  Hover anywhere across the timeline to preview keyframe scenes and timestamps. Local files, network sources, and cloud/online streams are supported; loading shows "Loading preview…".
- **Cached Posters & Sprite Sheets**
  While paused and idle, Kyna generates thumbnail sprite sheets and posters for long videos in the background; playlist and cloud drive rows show cached covers without fetching them again.
- **Precision Stepping**
  Press arrow keys <kbd>→</kbd> / <kbd>←</kbd> to jump forward or backward smoothly.

---

## 🖼️ Full Thumbnail Overview

![Thumbnail overview page (screenshot placeholder)](/assets/images/docs/thumbnail-overview.png)

- For **local videos at least 3 minutes long**, a grid-icon **Thumbnail overview** button appears next to the **Thumbnails** button on the left side of the control bar.
- Click it to open a full-page overview covering the playback area: roughly one evenly sampled frame every 10 seconds, up to 64 thumbnails, arranged in 2–7 responsive columns with scrolling.
- The thumbnail matching the current playback position is highlighted; click any thumbnail to jump to that time and close the overview.
- Close the overview with the Back button at the top left or <kbd>Esc</kbd>; the page blocks clicks and wheel events so controls underneath are never triggered accidentally.
- Short videos (under 3 minutes), audio-only files, and media limited to the inline timeline strip do not show the overview button and keep the original thumbnail strip button. The full overview currently targets long local videos; cloud and online streams use hover previews and cached covers.

---

## 🔁 Loop & Playback Modes

Click the loop icon on the right side of the control bar to cycle modes:
- 🔁 **Loop All**: Cycles the playlist continuously—perfect for binge-watching.
- 🔂 **Repeat Single**: Repeats the current video endlessly for dance/skills practice.
- 🔀 **Shuffle**: Plays list items in random order for music libraries.
- ➡️ **Sequential**: Plays sequentially and stops at the end of the list.

---

## 🖥️ Fullscreen & Continuous Playback

- Press <kbd>F</kbd> or double-click the video to enter / exit fullscreen; press <kbd>Esc</kbd> to close an open layer or exit fullscreen.
- When a video ends in fullscreen and playback automatically advances to the next file, **fullscreen stays active** instead of dropping back to windowed mode between files. Loop all and repeat one also keep fullscreen.
- Manually stopping playback or a playback error exits fullscreen as before.
