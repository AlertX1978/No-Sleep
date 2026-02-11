# Quick Start Guide - Human-Like Mouse Mover

## 🚀 Quick Start (3 Steps)

1. **Run the main app:**
   ```bash
   python nosleep.py
   ```
   The app auto-starts and begins moving your mouse naturally every 30 seconds.

2. **Use commands** (type and press Enter):
   - `status` - Check current settings
   - `interval 60` - Change to 60 seconds between moves
   - `range 100` - Allow movements up to 100 pixels
   - `pause` - Temporarily pause/resume
   - `quit` - Exit
   - Tip: Default values are stored in `settings.ini` (created on first run). Edit `interval_seconds` and `range_pixels` there before launching if you want.

3. **That's it!** Your computer won't go to sleep. Press Ctrl+C to stop anytime.

---

## 🧪 Test the Improvements

### See a Single Movement in Detail
```bash
python test_movement.py
```
Shows one movement with all features explained.

### Compare Old vs New Algorithm
```bash
python compare_movement.py
```
Performs two movements side-by-side so you can see the difference!

---

## ❓ What Makes This "Human-Like"?

The new algorithm includes:

| Feature | What It Does |
|---------|-------------|
| 🌀 **Bezier Curves** | Smooth arcs instead of straight lines |
| 🏃 **Variable Speed** | Accelerates, maintains momentum, decelerates |
| 🎯 **Overshoot** | Goes slightly past target, then corrects (30% of moves) |
| 🤏 **Micro-movements** | Tiny 1-3 pixel adjustments like hand tremor |
| 📊 **Noise** | Small random deviations along the path |
| ⏱️ **Variable Timing** | Random intervals to avoid patterns |
| 😴 **Fidgeting** | Occasional tiny movements during idle time |

---

## 🎮 Common Usage Patterns

### For Gaming/Streaming (Longer Sessions)
```
python nosleep.py
interval 120    # Move every 2 minutes
range 30        # Small movements
```

### For Work (Subtle Activity)
```
python nosleep.py
interval 45     # Move every 45 seconds
range 25        # Very small movements
```

### For Presentations (Minimal Distraction)
```
python nosleep.py
interval 90     # Move every 1.5 minutes
range 20        # Tiny movements
```

---

## 📝 Files Overview

| File | Purpose |
|------|---------|
| `nosleep.py` | Main application (run this) |
| `test_movement.py` | Single movement demo |
| `compare_movement.py` | Side-by-side comparison |
| `IMPROVEMENTS.md` | Technical details of improvements |
| `README.md` | Full documentation |

---

## ⚡ Quick Commands Reference

While running `nosleep.py`:

```
start      → Begin mouse movements
stop       → Stop mouse movements
pause      → Toggle pause/resume
status     → Show current settings
interval X → Set seconds between movements
range X    → Set max movement distance (pixels)
help       → Show all commands
quit       → Exit application
```

---

## 🔧 Troubleshooting

**Mouse not moving?**
- Check if paused: type `status`
- Try `stop` then `start`

**Movements too big/small?**
- Adjust with: `range 25` (smaller) or `range 100` (bigger)

**Too frequent/infrequent?**
- Adjust with: `interval 60` (every minute) or `interval 120` (every 2 min)

**Want to test without waiting?**
- Use `test_movement.py` for instant demonstration

---

## 💡 Pro Tips

1. **Test first**: Run `compare_movement.py` to see the difference
2. **Adjust to your needs**: Use `interval` and `range` commands
3. **Background use**: Minimize the window and let it run
4. **Safe exit**: Always use Ctrl+C or `quit` command
5. **Check status**: Use `status` command to verify settings

---

## 🎯 Success Indicators

You'll know it's working when you see:
- ✅ Timestamped movement logs in console
- ✅ "Next movement in X seconds" messages
- ✅ Mouse cursor moving smoothly in curved paths
- ✅ Computer staying awake

---

## 🛡️ Safety Features

- Moves mouse to corner = emergency stop (pyautogui failsafe)
- Stays within screen boundaries automatically
- Ctrl+C always works for clean shutdown
- Graceful error handling - keeps running if one movement fails

---

**Ready to start?** → `python nosleep.py`

**Want to see it in action first?** → `python test_movement.py`
