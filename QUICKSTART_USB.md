# Quick Start - USB Mouse Simulator

## For PowerAutomate Desktop Users

### The Problem
- PowerAutomate Desktop moves cursor
- But screensaver still activates
- Why? No USB/hardware input signals

### The Solution
`nosleep_usb.py` - Sends REAL USB-level input via Windows SendInput API

---

## 3-Step Quick Start

### 1. Test It
```bash
python test_usb_input.py
```
Verifies USB input works.

### 2. Run It
```bash
python nosleep_usb.py
```
Or double-click: `run_usb_simulator.bat`

### 3. Use It With PowerAutomate
- Start `nosleep_usb.py` first
- Then run your PowerAutomate flow
- Both work together - no screensaver!

---

## Commands While Running

- `status` - Check current status
- `interval 60` - Change to 60 seconds between movements
- `range 20` - Change movement size to 20 pixels
- Tip: Defaults live in `settings.ini` (created on first run). When running `nosleep_usb.py` it lives next to the script; when running the packaged EXE it will be created in the launch folder (or alongside the EXE). Edit `interval_seconds`/`range_pixels` there to set your preferred baseline before starting.
- `pause` - Pause/resume
- `quit` - Exit

---

## Why This Works

**PyAutoGUI/PowerAutomate:**
- Only moves cursor on screen
- No USB signals sent
- Screensaver activates ❌

**SendInput API (This Solution):**
- Moves cursor on screen
- Sends USB-level input signals
- Screensaver prevented ✅

---

## Files You Need

- **nosleep_usb.py** - Main app (USE THIS)
- **test_usb_input.py** - Test USB input
- **run_usb_simulator.bat** - Easy launcher

---

## Quick Tips

**For long sessions:**
```
interval 60
range 15
```

**For overnight:**
```
interval 90
range 10
```

**Check it's working:**
- Look for log messages like:
  ```
  [HH:MM:SS] Sending USB signals from (x1, y1) to (x2, y2)
  [HH:MM:SS] ✓ USB input signals sent successfully
  ```

---

## Technical Details

Uses Windows **SendInput API**:
- Official Microsoft API for input injection
- Used by Remote Desktop, accessibility tools
- Generates hardware-level input events
- Windows sees it as real USB mouse input

**Result:** Screensaver prevention that actually works!

---

## Run It Now

```bash
python nosleep_usb.py
```

Done! Your PowerAutomate flows will run without screensaver interruption.
