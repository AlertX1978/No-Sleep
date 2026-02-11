#!/usr/bin/env python3
"""
Test script to demonstrate human-like mouse movement
This will perform a single mouse movement to show the improved algorithm
"""

import pyautogui
import random
import time
import math

def bezier_curve(p0, p1, p2, p3, num_points=100):
    """Generate points along a cubic Bezier curve"""
    points = []
    for i in range(num_points + 1):
        t = i / num_points
        x = (1-t)**3 * p0[0] + 3*(1-t)**2 * t * p1[0] + 3*(1-t) * t**2 * p2[0] + t**3 * p3[0]
        y = (1-t)**3 * p0[1] + 3*(1-t)**2 * t * p1[1] + 3*(1-t) * t**2 * p2[1] + t**3 * p3[1]
        points.append((x, y))
    return points

def ease_in_out_cubic(t):
    """Cubic easing function"""
    if t < 0.5:
        return 4 * t * t * t
    else:
        return 1 - pow(-2 * t + 2, 3) / 2

def human_mouse_move(start_x, start_y, end_x, end_y):
    """Perform realistic human-like mouse movement"""
    print(f"\n🖱️  Moving mouse from ({start_x}, {start_y}) to ({end_x}, {end_y})")
    
    # Calculate distance
    distance = math.sqrt((end_x - start_x)**2 + (end_y - start_y)**2)
    print(f"📏 Distance: {distance:.1f} pixels")
    
    # Generate Bezier curve with random control points
    mid_x = (start_x + end_x) / 2
    mid_y = (start_y + end_y) / 2
    offset_range = distance * 0.2
    
    cp1_x = start_x * 0.7 + mid_x * 0.3 + random.uniform(-offset_range, offset_range)
    cp1_y = start_y * 0.7 + mid_y * 0.3 + random.uniform(-offset_range, offset_range)
    cp2_x = mid_x * 0.3 + end_x * 0.7 + random.uniform(-offset_range, offset_range)
    cp2_y = mid_y * 0.3 + end_y * 0.7 + random.uniform(-offset_range, offset_range)
    
    num_points = max(int(distance / 2), 20)
    bezier_points = bezier_curve(
        (start_x, start_y),
        (cp1_x, cp1_y),
        (cp2_x, cp2_y),
        (end_x, end_y),
        num_points
    )
    
    print(f"🎯 Generated {len(bezier_points)} points along curved path")
    print("⏱️  Moving with variable speed (watch your mouse!)...")
    time.sleep(1)
    
    # Move with variable speed
    base_duration = 0.3 + (distance / 800.0)
    
    for i, (x, y) in enumerate(bezier_points):
        progress = i / max(len(bezier_points) - 1, 1)
        eased_progress = ease_in_out_cubic(progress)
        
        pyautogui.moveTo(int(x), int(y))
        
        if i < len(bezier_points) - 1:
            base_delay = base_duration / len(bezier_points)
            speed_factor = 1.0 + math.sin(progress * math.pi) * 0.3
            delay = base_delay * speed_factor * random.uniform(0.7, 1.3)
            time.sleep(max(0.001, delay))
    
    # Overshoot and correction
    if random.random() < 0.5:
        print("↗️  Adding natural overshoot correction...")
        overshoot_x = end_x + random.randint(-3, 3)
        overshoot_y = end_y + random.randint(-3, 3)
        pyautogui.moveTo(overshoot_x, overshoot_y)
        time.sleep(0.03)
        pyautogui.moveTo(end_x, end_y)
    
    print("✅ Movement complete!")

def main():
    print("=" * 50)
    print("🖱️  HUMAN-LIKE MOUSE MOVEMENT TEST")
    print("=" * 50)
    
    screen_width, screen_height = pyautogui.size()
    print(f"\n📺 Screen size: {screen_width}x{screen_height}")
    
    current_x, current_y = pyautogui.position()
    print(f"🔵 Current position: ({current_x}, {current_y})")
    
    # Calculate a destination (not too far)
    angle = random.uniform(0, 2 * math.pi)
    distance = random.uniform(100, 300)
    new_x = int(current_x + distance * math.cos(angle))
    new_y = int(current_y + distance * math.sin(angle))
    
    # Keep within bounds
    padding = 100
    new_x = max(padding, min(screen_width - padding, new_x))
    new_y = max(padding, min(screen_height - padding, new_y))
    
    print(f"🎯 Target position: ({new_x}, {new_y})")
    print("\n⏳ Starting in 2 seconds... (watch your mouse cursor!)")
    time.sleep(2)
    
    # Perform the movement
    human_mouse_move(current_x, current_y, new_x, new_y)
    
    # Demonstrate micro-movement
    print("\n🔍 Demonstrating micro-movement (tiny adjustment)...")
    time.sleep(1)
    final_x, final_y = pyautogui.position()
    micro_x = final_x + random.randint(-3, 3)
    micro_y = final_y + random.randint(-3, 3)
    pyautogui.moveTo(micro_x, micro_y, duration=random.uniform(0.1, 0.3))
    print("✅ Micro-movement complete!")
    
    print("\n" + "=" * 50)
    print("Test completed successfully! 🎉")
    print("=" * 50)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⏹️  Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
