#!/usr/bin/env python3
"""
No-Sleep Mouse Mover
A simple application that emulates human-like mouse movements to prevent computer sleep.
"""

import configparser
import math
import random
import signal
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import pyautogui

SETTINGS_PATH = Path(__file__).with_name("settings.ini")

class NoSleepApp:
    def __init__(self):
        self.running = False
        self.paused = False
        self.move_interval = 30  # seconds between movements
        self.movement_range = 50  # pixels
        self.natural_variation = True
        self.screen_width, self.screen_height = pyautogui.size()

        # Load persisted settings (Interval/Range) from settings.ini
        self._load_settings()
        
        # Prevent pyautogui from raising an exception when moving mouse to screen corners
        pyautogui.FAILSAFE = True
        
        # Store original mouse position
        self.original_pos = pyautogui.position()
        
        print(f"Screen size: {self.screen_width}x{self.screen_height}")
        print("No-Sleep Mouse Mover initialized")
        print("Press Ctrl+C to stop")
        
    def log_message(self, message):
        """Print timestamped message"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {message}")

    def _safe_getint(self, config, section, option, fallback, minimum=None):
        """Read int from config with validation and fallback."""
        try:
            value = config.getint(section, option, fallback=fallback)
            if minimum is not None:
                value = max(minimum, value)
            return value
        except (ValueError, TypeError):
            self.log_message(f"Ignoring invalid value for '{option}' in settings.ini")
            return fallback

    def _load_settings(self):
        """Load interval and range from settings.ini (create file if missing)."""
        config = configparser.ConfigParser()
        interval = self.move_interval
        movement_range = self.movement_range

        if SETTINGS_PATH.exists():
            config.read(SETTINGS_PATH)
            if config.has_section("settings"):
                interval = self._safe_getint(config, "settings", "interval_seconds", interval, minimum=1)
                movement_range = self._safe_getint(config, "settings", "range_pixels", movement_range, minimum=10)
        else:
            # Create a settings file with defaults so the user can edit it
            config["settings"] = {}

        self.move_interval = interval
        self.movement_range = movement_range

        self._write_settings(self.move_interval, self.movement_range, existing_config=config)

    def _write_settings(self, interval, movement_range, existing_config=None):
        """Persist interval and range to settings.ini."""
        config = existing_config or configparser.ConfigParser()
        if not config.has_section("settings"):
            config["settings"] = {}

        config["settings"]["interval_seconds"] = str(interval)
        config["settings"]["range_pixels"] = str(movement_range)

        with SETTINGS_PATH.open("w", encoding="utf-8") as f:
            config.write(f)
        
    def bezier_curve(self, p0, p1, p2, p3, num_points=100):
        """Generate points along a cubic Bezier curve"""
        points = []
        for i in range(num_points + 1):
            t = i / num_points
            # Cubic Bezier formula
            x = (1-t)**3 * p0[0] + 3*(1-t)**2 * t * p1[0] + 3*(1-t) * t**2 * p2[0] + t**3 * p3[0]
            y = (1-t)**3 * p0[1] + 3*(1-t)**2 * t * p1[1] + 3*(1-t) * t**2 * p2[1] + t**3 * p3[1]
            points.append((x, y))
        return points
    
    def ease_in_out_cubic(self, t):
        """Cubic easing function for natural acceleration/deceleration"""
        if t < 0.5:
            return 4 * t * t * t
        else:
            return 1 - pow(-2 * t + 2, 3) / 2
    
    def ease_out_quad(self, t):
        """Quadratic ease-out for smooth deceleration"""
        return 1 - (1 - t) * (1 - t)
    
    def add_noise_to_path(self, points, noise_amount=2.0):
        """Add small random deviations to make path more human-like"""
        noisy_points = []
        for i, (x, y) in enumerate(points):
            # Reduce noise at start and end for smoother beginning/ending
            noise_factor = math.sin(i / len(points) * math.pi)
            noise_x = random.uniform(-noise_amount, noise_amount) * noise_factor
            noise_y = random.uniform(-noise_amount, noise_amount) * noise_factor
            noisy_points.append((x + noise_x, y + noise_y))
        return noisy_points
    
    def generate_human_like_movement(self, start_x, start_y, end_x, end_y):
        """Generate highly realistic human-like mouse movement using Bezier curves"""
        # Calculate distance
        distance = math.sqrt((end_x - start_x)**2 + (end_y - start_y)**2)
        
        # Number of points based on distance (more points = smoother movement)
        num_points = max(int(distance / 2), 20)
        
        # Generate control points for Bezier curve
        # Add some randomness to create natural arc
        mid_x = (start_x + end_x) / 2
        mid_y = (start_y + end_y) / 2
        
        # Create control points offset from the straight line
        offset_range = distance * 0.2  # 20% of distance for natural curve
        
        # Random control point 1 (closer to start)
        cp1_x = start_x * 0.7 + mid_x * 0.3 + random.uniform(-offset_range, offset_range)
        cp1_y = start_y * 0.7 + mid_y * 0.3 + random.uniform(-offset_range, offset_range)
        
        # Random control point 2 (closer to end)
        cp2_x = mid_x * 0.3 + end_x * 0.7 + random.uniform(-offset_range, offset_range)
        cp2_y = mid_y * 0.3 + end_y * 0.7 + random.uniform(-offset_range, offset_range)
        
        # Generate Bezier curve
        bezier_points = self.bezier_curve(
            (start_x, start_y),
            (cp1_x, cp1_y),
            (cp2_x, cp2_y),
            (end_x, end_y),
            num_points
        )
        
        # Add noise for human-like imperfection
        noisy_points = self.add_noise_to_path(bezier_points, noise_amount=1.5)
        
        # Convert to integer coordinates and remove duplicates
        final_points = []
        last_point = None
        for x, y in noisy_points:
            point = (int(x), int(y))
            if point != last_point:  # Skip duplicate points
                final_points.append(point)
                last_point = point
        
        return final_points
        
    def move_mouse_naturally(self):
        """Move mouse in a natural, human-like pattern with realistic speed variation"""
        current_x, current_y = pyautogui.position()
        
        # Generate random movement within range
        if self.natural_variation:
            # Create more natural movement patterns
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(10, self.movement_range)
            
            new_x = current_x + int(distance * math.cos(angle))
            new_y = current_y + int(distance * math.sin(angle))
        else:
            # Simple random movement
            new_x = current_x + random.randint(-self.movement_range, self.movement_range)
            new_y = current_y + random.randint(-self.movement_range, self.movement_range)
        
        # Keep within screen bounds with padding
        padding = 50
        new_x = max(padding, min(self.screen_width - padding, new_x))
        new_y = max(padding, min(self.screen_height - padding, new_y))
        
        # Generate natural movement path using Bezier curves
        movement_points = self.generate_human_like_movement(current_x, current_y, new_x, new_y)
        
        # Calculate total distance for timing
        total_distance = math.sqrt((new_x - current_x)**2 + (new_y - current_y)**2)
        
        # Base duration in seconds (slower for longer distances)
        base_duration = 0.2 + (total_distance / 1000.0)  # 0.2-1.2 seconds typically
        base_duration *= random.uniform(0.8, 1.3)  # Add variation
        
        # Move mouse along the path with variable speed
        num_points = len(movement_points)
        for i, point in enumerate(movement_points):
            if not self.running:
                break
            
            # Calculate progress (0 to 1)
            progress = i / max(num_points - 1, 1)
            
            # Apply easing function for natural acceleration/deceleration
            eased_progress = self.ease_in_out_cubic(progress)
            
            # Move to point
            pyautogui.moveTo(point[0], point[1])
            
            # Variable delay based on position in movement
            # Faster in the middle, slower at start and end
            if i < num_points - 1:
                # Calculate delay with variation
                base_delay = base_duration / num_points
                
                # Add speed variation based on progress
                speed_factor = 1.0 + math.sin(progress * math.pi) * 0.3
                delay = base_delay * speed_factor
                
                # Add tiny random variations
                delay *= random.uniform(0.7, 1.3)
                
                # Occasionally add a tiny pause (human hesitation)
                if random.random() < 0.05:  # 5% chance
                    delay += random.uniform(0.01, 0.03)
                
                time.sleep(max(0.001, delay))
        
        # Small overshoot and correction (common in human movement)
        if random.random() < 0.3 and self.running:  # 30% chance
            overshoot_x = new_x + random.randint(-3, 3)
            overshoot_y = new_y + random.randint(-3, 3)
            pyautogui.moveTo(overshoot_x, overshoot_y)
            time.sleep(random.uniform(0.02, 0.05))
            pyautogui.moveTo(new_x, new_y)
            time.sleep(random.uniform(0.01, 0.03))
            
        self.log_message(f"Mouse moved from ({current_x}, {current_y}) to ({new_x}, {new_y})")
        
    def add_random_variation(self):
        """Add random variations to timing and behavior"""
        # Vary the interval slightly
        variation = random.uniform(0.8, 1.2)
        return self.move_interval * variation
        
    def perform_micro_movement(self):
        """Perform tiny, subtle mouse movements like real humans do"""
        current_x, current_y = pyautogui.position()
        
        # Very small movement (1-3 pixels)
        micro_x = current_x + random.randint(-3, 3)
        micro_y = current_y + random.randint(-3, 3)
        
        # Keep within bounds
        micro_x = max(10, min(self.screen_width - 10, micro_x))
        micro_y = max(10, min(self.screen_height - 10, micro_y))
        
        # Slow, subtle movement
        pyautogui.moveTo(micro_x, micro_y, duration=random.uniform(0.1, 0.3))
        
    def movement_loop(self):
        """Main movement loop with realistic human behavior patterns"""
        self.log_message("Mouse movement started")
        
        while self.running:
            if not self.paused:
                try:
                    # Main movement
                    self.move_mouse_naturally()
                    
                    # Occasionally perform additional micro-movements (humans rarely make just one movement)
                    if random.random() < 0.4:  # 40% chance
                        time.sleep(random.uniform(0.1, 0.5))
                        self.perform_micro_movement()
                        self.log_message("Performed micro-adjustment")
                    
                    # Random interval with variation
                    next_interval = self.add_random_variation()
                    self.log_message(f"Next movement in {next_interval:.1f} seconds")
                    
                    # Sleep in small increments to allow for quick stopping
                    sleep_time = 0
                    while sleep_time < next_interval and self.running:
                        # Occasionally perform tiny movements during idle time (fidgeting)
                        if random.random() < 0.1 and sleep_time > 5:  # 10% chance after 5 sec
                            self.perform_micro_movement()
                        
                        time.sleep(0.5)
                        sleep_time += 0.5
                        
                except Exception as e:
                    self.log_message(f"Error during mouse movement: {e}")
                    time.sleep(1)
            else:
                time.sleep(1)
                
    def start(self):
        """Start the mouse movement"""
        if self.running:
            self.log_message("Already running!")
            return
            
        self.running = True
        self.paused = False
        
        # Start movement in separate thread
        self.movement_thread = threading.Thread(target=self.movement_loop, daemon=True)
        self.movement_thread.start()
        
    def stop(self):
        """Stop the mouse movement"""
        if not self.running:
            return
            
        self.log_message("Stopping mouse movement...")
        self.running = False
        
        # Wait for thread to finish
        if hasattr(self, 'movement_thread'):
            self.movement_thread.join(timeout=2)
            
        self.log_message("Mouse movement stopped")
        
    def pause(self):
        """Pause/unpause the mouse movement"""
        self.paused = not self.paused
        status = "paused" if self.paused else "resumed"
        self.log_message(f"Mouse movement {status}")
        
    def set_interval(self, seconds):
        """Set movement interval"""
        self.move_interval = max(1, seconds)
        self.log_message(f"Movement interval set to {self.move_interval} seconds")
        self._write_settings(self.move_interval, self.movement_range)
        
    def set_range(self, pixels):
        """Set movement range"""
        self.movement_range = max(10, pixels)
        self.log_message(f"Movement range set to {self.movement_range} pixels")
        self._write_settings(self.move_interval, self.movement_range)

def signal_handler(signum, frame):
    """Handle Ctrl+C gracefully"""
    print("\nShutting down...")
    if 'app' in globals():
        app.stop()
    sys.exit(0)

def print_help():
    """Print usage instructions"""
    print("\n=== No-Sleep Mouse Mover ===")
    print("Commands:")
    print("  start    - Start mouse movement")
    print("  stop     - Stop mouse movement")
    print("  pause    - Pause/resume movement")
    print("  status   - Show current status")
    print("  interval <seconds> - Set movement interval (default: 30)")
    print("  range <pixels>     - Set movement range (default: 50)")
    print("  help     - Show this help")
    print("  quit     - Exit application")
    print("\nPress Ctrl+C to exit at any time")

def main():
    """Main application entry point"""
    global app
    
    # Set up signal handler for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    
    print("=== No-Sleep Mouse Mover ===")
    print("Initializing...")
    
    try:
        app = NoSleepApp()
        
        print_help()
        
        # Auto-start for convenience
        print("\nAuto-starting mouse movement...")
        app.start()
        
        # Simple command interface
        while True:
            try:
                command = input("\nEnter command (help for options): ").strip().lower()
                
                if command == "start":
                    app.start()
                elif command == "stop":
                    app.stop()
                elif command == "pause":
                    app.pause()
                elif command == "status":
                    status = "running" if app.running else "stopped"
                    if app.running and app.paused:
                        status += " (paused)"
                    print(f"Status: {status}")
                    print(f"Interval: {app.move_interval}s, Range: {app.movement_range}px")
                elif command.startswith("interval "):
                    try:
                        seconds = int(command.split()[1])
                        app.set_interval(seconds)
                    except (IndexError, ValueError):
                        print("Usage: interval <seconds>")
                elif command.startswith("range "):
                    try:
                        pixels = int(command.split()[1])
                        app.set_range(pixels)
                    except (IndexError, ValueError):
                        print("Usage: range <pixels>")
                elif command == "help":
                    print_help()
                elif command in ["quit", "exit", "q"]:
                    break
                else:
                    print("Unknown command. Type 'help' for options.")
                    
            except EOFError:
                break
            except Exception as e:
                print(f"Error: {e}")
                
    except ImportError as e:
        print(f"Error: Missing required module - {e}")
        print("Please install required packages with: pip install pyautogui")
        return 1
    except Exception as e:
        print(f"Error: {e}")
        return 1
    finally:
        if 'app' in locals():
            app.stop()
        print("Goodbye!")
        
    return 0

if __name__ == "__main__":
    sys.exit(main())
