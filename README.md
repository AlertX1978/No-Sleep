# No-Sleep Mouse Mover

A simple Python application that emulates human-like mouse movements to prevent your computer from going to sleep or activating the screensaver.

## Features

- **Human-like mouse movements**: Natural curved paths with random variations
- **Configurable settings**: Adjust movement frequency and range
- **Interactive controls**: Start, stop, pause, and configure on the fly
- **Safe operation**: Keeps movements within screen bounds with padding
- **Graceful shutdown**: Ctrl+C to exit cleanly

## Requirements

- Python 3.6+
- pyautogui library

## Installation

1. Make sure Python is installed on your system
2. Install the required dependency:
   ```
   pip install pyautogui
   ```

## Usage

Run the application:
```
python nosleep.py
```

### Commands

Once the application is running, you can use these commands:

- `start` - Start mouse movement
- `stop` - Stop mouse movement
- `pause` - Pause/resume movement
- `status` - Show current status
- `interval <seconds>` - Set movement interval (default: 30 seconds)
- `range <pixels>` - Set movement range (default: 50 pixels)
- `help` - Show help
- `quit` - Exit application

### Configure defaults with settings.ini

- The app reads `settings.ini` (created on first run) in the project folder
- Edit under `[settings]`: `interval_seconds` controls how often the mouse moves, `range_pixels` controls distance
- Changes made with the `interval` and `range` commands are saved back into `settings.ini`

### Examples

```
Enter command: interval 60    # Move mouse every 60 seconds
Enter command: range 100      # Allow movements up to 100 pixels
Enter command: pause          # Pause movements
Enter command: start          # Resume movements
```

## How It Works

The application uses advanced algorithms to create highly realistic mouse movements every 30 seconds (configurable). The movements simulate actual human behavior with:

### 🎯 Advanced Movement Features

- **Bezier Curves**: Smooth, natural arcs instead of straight lines
- **Variable Speed**: Acceleration at start, momentum in middle, deceleration at end
- **Easing Functions**: Cubic easing for natural motion physics
- **Overshoot & Correction**: 30% of movements include natural overshoot with quick correction
- **Micro-movements**: Tiny adjustments (1-3 pixels) simulating hand tremor
- **Noise & Jitter**: Small random deviations along the path for realism
- **Fidgeting Behavior**: Occasional micro-movements during idle periods
- **Variable Timing**: Random timing variations (±20%) to avoid patterns
- **Safe Boundaries**: Keeps cursor within screen bounds with padding

### 🧪 Test the Movement

Run `test_movement.py` to see a detailed demonstration of a single movement with all behaviors explained in real-time.

## Safety Features

- **Failsafe**: Move mouse to screen corner to stop (pyautogui feature)
- **Boundary checking**: Keeps cursor within screen bounds
- **Graceful shutdown**: Responds to Ctrl+C
- **Error handling**: Continues running even if individual movements fail

## Notes

- The application auto-starts when launched for convenience
- All movements are logged with timestamps
- Works on Windows, macOS, and Linux
- Designed to be lightweight and unobtrusive

## License

This project is open source and available under the MIT License.
