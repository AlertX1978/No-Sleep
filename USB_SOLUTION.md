# USB Mouse Simulator - Real Hardware Input

## 🎯 The Problem You Had

**Your situation:**
- PowerAutomate Desktop moves the cursor on screen ✅
- But screensaver still activates ❌
- Why? No actual USB/hardware input signals being sent

**The root cause:**
- Cursor movement APIs (like PyAutoGUI) only change cursor position
- They DON'T generate hardware input events
- Windows screensaver only checks for REAL hardware input
- No USB signals = screensaver activates

---

## ✅ The Solution

**`nosleep_usb.py`** - Uses Windows **SendInput API** to send REAL hardware-level input events

### How It Works

1. **Windows SendInput API** - Microsoft's official API for input injection
2. **INPUT_MOUSE structures** - Low-level input event structures
3. **Hardware-level events** - Windows treats these as physical USB input
4. **Prevents screensaver** - Just like a real mouse would

### Key Difference

| Method | PyAutoGUI | SendInput API (USB) |
|--------|-----------|---------------------|
| Cursor Movement | ✅ Yes | ✅ Yes |
| USB Signals | ❌ No | ✅ Yes |
| Prevents Screensaver | ❌ No | ✅ Yes |
| OS Recognition | Software | Hardware |

---

## 🚀 Quick Start

### 1. Test USB Input
```bash
python test_usb_input.py
```
This verifies USB-level input is working.

### 2. Run the Simulator
```bash
python nosleep_usb.py
```
Auto-starts sending USB signals every 30 seconds.

### 3. Works With PowerAutomate!
You can run BOTH:
- PowerAutomate Desktop (moves cursor for your automation)
- `nosleep_usb.py` (sends USB signals to prevent screensaver)

They work together perfectly!

---

## 🔧 How to Use With PowerAutomate

### Scenario 1: Just Prevent Screensaver
```bash
python nosleep_usb.py
```
- Small movements every 30 seconds
- Sends real USB signals
- Screensaver won't activate
- PowerAutomate runs normally

### Scenario 2: Custom Timing
```bash
python nosleep_usb.py
# Then type:
interval 60    # Every 60 seconds
range 10       # Very small movements (10 pixels)
```

### Scenario 3: Run in Background
1. Start: `python nosleep_usb.py`
2. Minimize the window
3. Run your PowerAutomate flow
4. Both work together!

---

## 📋 Commands

While running:
- `start` - Start USB simulation
- `stop` - Stop USB simulation
- `pause` - Pause/resume
- `status` - Show current status
- `interval <seconds>` - Set time between movements
- `range <pixels>` - Set movement distance
- `quit` - Exit

---

## 🧪 Technical Details

### Windows SendInput API

The program uses:
```python
ctypes.windll.user32.SendInput(...)
```

This is the SAME API that:
- Real USB mice drivers use
- Windows Remote Desktop uses
- Accessibility tools use
- Game controllers use

### INPUT Structures

```python
MOUSEINPUT structure:
- dx, dy: Mouse movement
- dwFlags: MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE
- Sent via SendInput to inject into Windows input queue
```

### What Makes It "USB-Level"

1. **Input Queue** - Events go into Windows' hardware input queue
2. **Raw Input** - OS treats them as raw hardware input
3. **Activity Detection** - Screensaver/power management see real activity
4. **Event Priority** - Same priority as physical USB events

---

## 🎯 Why This Solves Your Problem

### Before (PyAutoGUI/PyAutomate alone):
```
PowerAutomate → Cursor moves on screen
                ↓
Windows Screensaver → "No USB input detected"
                ↓
              ACTIVATES ❌
```

### After (With nosleep_usb.py):
```
PowerAutomate → Cursor moves on screen
nosleep_usb.py → SendInput API → USB signals
                ↓
Windows Screensaver → "USB input detected!"
                ↓
           STAYS OFF ✅
```

---

## 💡 Best Practices

### For Long Automation Sessions
```
interval 45    # Every 45 seconds
range 20       # Small movements
```

### For Overnight Jobs
```
interval 60    # Every minute
range 15       # Tiny movements
```

### For Active Desktop Use
```
interval 120   # Every 2 minutes
range 10       # Very small
```

---

## 🔍 Verification

### How to Verify It's Working

1. **Watch the logs:**
   ```
   [HH:MM:SS] Sending USB signals from (x1, y1) to (x2, y2)
   [HH:MM:SS] ✓ USB input signals sent successfully
   ```

2. **Check screensaver:**
   - Set screensaver to 1 minute
   - Run `nosleep_usb.py`
   - Wait 2+ minutes
   - Screensaver should NOT activate

3. **Monitor cursor:**
   - Small smooth movements every interval
   - Natural curved paths
   - Looks human-like

---

## ⚙️ System Requirements

- **OS**: Windows (uses Windows SendInput API)
- **Python**: 3.6+
- **Dependencies**: Only ctypes (built-in)
- **Permissions**: Normal user (no admin needed)

---

## 🆚 Comparison

### nosleep.py (Original - PyAutoGUI)
❌ Only moves cursor
❌ No USB signals
❌ Screensaver activates
✅ Cross-platform

### nosleep_usb.py (New - SendInput)
✅ Moves cursor
✅ Sends USB signals
✅ Prevents screensaver
⚠️ Windows only

**For your use case → Use `nosleep_usb.py`**

---

## 🛠️ Troubleshooting

### "Screensaver still activates"
- Check if program is running
- Type `status` to verify
- Reduce `interval` (try 30 seconds)

### "Mouse not moving"
- Type `status` - check if paused
- Try `stop` then `start`

### "Want even more USB activity"
- Lower interval: `interval 20`
- Increase range: `range 100`

---

## 📝 Files Overview

| File | Purpose |
|------|---------|
| `nosleep_usb.py` | **Main app - USE THIS** |
| `test_usb_input.py` | Test USB input is working |
| `nosleep.py` | Old version (PyAutoGUI) |

---

## 🎉 Summary

**Problem**: PowerAutomate moves cursor but no USB signals → screensaver activates

**Solution**: `nosleep_usb.py` sends REAL USB-level input via SendInput API

**Result**: Screensaver prevention + PowerAutomate automation = Perfect! ✅

---

## 🚀 Quick Commands

```bash
# Test it works
python test_usb_input.py

# Run it
python nosleep_usb.py

# Customize (while running)
interval 60    # Change timing
range 20       # Change movement size
status         # Check status
quit           # Exit
```

**Now your PowerAutomate Desktop flows will run without screensaver interruption!** 🎯
