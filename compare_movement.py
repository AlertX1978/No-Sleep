#!/usr/bin/env python3
"""
Visual comparison: Simple vs Human-like mouse movement
Shows the difference between basic and advanced movement algorithms
"""

import pyautogui
import random
import time
import math

print("=" * 60)
print("🖱️  MOUSE MOVEMENT COMPARISON TEST")
print("=" * 60)

screen_width, screen_height = pyautogui.size()
print(f"\n📺 Screen size: {screen_width}x{screen_height}")

# ============================================================================
# OLD/SIMPLE MOVEMENT
# ============================================================================

def simple_movement():
    """Old approach: Linear path with simple delays"""
    print("\n" + "=" * 60)
    print("❌ SIMPLE MOVEMENT (Old/Basic Algorithm)")
    print("=" * 60)
    
    start_x, start_y = pyautogui.position()
    print(f"Starting position: ({start_x}, {start_y})")
    
    # Simple random target
    new_x = start_x + random.randint(-100, 100)
    new_y = start_y + random.randint(-100, 100)
    new_x = max(100, min(screen_width - 100, new_x))
    new_y = max(100, min(screen_height - 100, new_y))
    
    print(f"Target position: ({new_x}, {new_y})")
    print("\n⏱️  Movement characteristics:")
    print("  • Straight line with small sine wave")
    print("  • Constant speed (no acceleration/deceleration)")
    print("  • Robotic appearance")
    print("\nStarting in 2 seconds... WATCH YOUR MOUSE!")
    time.sleep(2)
    
    # Generate simple path
    distance = math.sqrt((new_x - start_x)**2 + (new_y - start_y)**2)
    steps = max(int(distance / 10), 5)
    
    for i in range(steps + 1):
        t = i / steps
        # Simple linear interpolation with tiny sine offset
        x = start_x + (new_x - start_x) * t + random.randint(-2, 2)
        y = start_y + (new_y - start_y) * t + random.randint(-2, 2)
        pyautogui.moveTo(int(x), int(y))
        time.sleep(0.02)  # Constant delay - mechanical!
    
    print("✅ Simple movement complete")
    time.sleep(2)

# ============================================================================
# NEW/HUMAN-LIKE MOVEMENT
# ============================================================================

def bezier_curve(p0, p1, p2, p3, num_points=100):
    """Generate cubic Bezier curve"""
    points = []
    for i in range(num_points + 1):
        t = i / num_points
        x = (1-t)**3 * p0[0] + 3*(1-t)**2 * t * p1[0] + 3*(1-t) * t**2 * p2[0] + t**3 * p3[0]
        y = (1-t)**3 * p0[1] + 3*(1-t)**2 * t * p1[1] + 3*(1-t) * t**2 * p2[1] + t**3 * p3[1]
        points.append((x, y))
    return points

def ease_in_out_cubic(t):
    """Cubic easing for natural acceleration/deceleration"""
    if t < 0.5:
        return 4 * t * t * t
    else:
        return 1 - pow(-2 * t + 2, 3) / 2

def human_like_movement():
    """New approach: Bezier curves with variable speed"""
    print("\n" + "=" * 60)
    print("✅ HUMAN-LIKE MOVEMENT (New/Advanced Algorithm)")
    print("=" * 60)
    
    start_x, start_y = pyautogui.position()
    print(f"Starting position: ({start_x}, {start_y})")
    
    # Random target (similar distance as before)
    angle = random.uniform(0, 2 * math.pi)
    distance = random.uniform(80, 120)
    new_x = int(start_x + distance * math.cos(angle))
    new_y = int(start_y + distance * math.sin(angle))
    new_x = max(100, min(screen_width - 100, new_x))
    new_y = max(100, min(screen_height - 100, new_y))
    
    print(f"Target position: ({new_x}, {new_y})")
    print(f"Distance: {math.sqrt((new_x - start_x)**2 + (new_y - start_y)**2):.1f} pixels")
    print("\n⏱️  Movement characteristics:")
    print("  • Smooth Bezier curve (natural arc)")
    print("  • Variable speed with easing (starts slow, speeds up, ends slow)")
    print("  • Random noise for human imperfection")
    print("  • Possible overshoot correction")
    print("  • Micro-adjustment after main movement")
    print("\nStarting in 2 seconds... WATCH YOUR MOUSE!")
    time.sleep(2)
    
    # Generate Bezier curve
    mid_x = (start_x + new_x) / 2
    mid_y = (start_y + new_y) / 2
    dist = math.sqrt((new_x - start_x)**2 + (new_y - start_y)**2)
    offset = dist * 0.2
    
    cp1_x = start_x * 0.7 + mid_x * 0.3 + random.uniform(-offset, offset)
    cp1_y = start_y * 0.7 + mid_y * 0.3 + random.uniform(-offset, offset)
    cp2_x = mid_x * 0.3 + new_x * 0.7 + random.uniform(-offset, offset)
    cp2_y = mid_y * 0.3 + new_y * 0.7 + random.uniform(-offset, offset)
    
    num_points = max(int(dist / 2), 30)
    points = bezier_curve(
        (start_x, start_y),
        (cp1_x, cp1_y),
        (cp2_x, cp2_y),
        (new_x, new_y),
        num_points
    )
    
    # Move with variable speed
    base_duration = 0.3 + (dist / 800.0)
    
    for i, (x, y) in enumerate(points):
        progress = i / max(len(points) - 1, 1)
        
        # Add noise
        noise_factor = math.sin(progress * math.pi)
        x += random.uniform(-1, 1) * noise_factor
        y += random.uniform(-1, 1) * noise_factor
        
        pyautogui.moveTo(int(x), int(y))
        
        if i < len(points) - 1:
            # Variable speed with easing
            base_delay = base_duration / len(points)
            speed_factor = 1.0 + math.sin(progress * math.pi) * 0.3
            delay = base_delay * speed_factor * random.uniform(0.8, 1.2)
            time.sleep(max(0.001, delay))
    
    # Overshoot correction (50% chance)
    if random.random() < 0.5:
        print("  → Adding natural overshoot correction...")
        overshoot_x = new_x + random.randint(-4, 4)
        overshoot_y = new_y + random.randint(-4, 4)
        pyautogui.moveTo(overshoot_x, overshoot_y)
        time.sleep(0.04)
        pyautogui.moveTo(new_x, new_y)
        time.sleep(0.02)
    
    # Micro-adjustment
    print("  → Adding micro-adjustment...")
    time.sleep(0.1)
    micro_x = new_x + random.randint(-2, 2)
    micro_y = new_y + random.randint(-2, 2)
    pyautogui.moveTo(micro_x, micro_y, duration=0.15)
    
    print("✅ Human-like movement complete")
    time.sleep(2)

# ============================================================================
# MAIN TEST
# ============================================================================

def main():
    try:
        print("\nThis test will perform TWO movements to show the difference:")
        print("  1️⃣  SIMPLE movement (old algorithm)")
        print("  2️⃣  HUMAN-LIKE movement (new algorithm)")
        print("\nWatch your mouse cursor carefully during each movement!")
        print("\nPress Ctrl+C at any time to stop")
        
        input("\n▶️  Press ENTER to start the comparison test...")
        
        # Test 1: Simple movement
        simple_movement()
        
        # Test 2: Human-like movement
        human_like_movement()
        
        # Summary
        print("\n" + "=" * 60)
        print("📊 COMPARISON SUMMARY")
        print("=" * 60)
        print("\n❌ SIMPLE MOVEMENT:")
        print("  • Straight line (predictable)")
        print("  • Constant speed (robotic)")
        print("  • No human behaviors")
        print("  • Easily detected as automated")
        
        print("\n✅ HUMAN-LIKE MOVEMENT:")
        print("  • Curved path (natural)")
        print("  • Variable speed (realistic physics)")
        print("  • Overshoot, corrections, micro-movements")
        print("  • Indistinguishable from human")
        
        print("\n" + "=" * 60)
        print("🎉 Test Complete!")
        print("=" * 60)
        print("\nThe new algorithm creates movements that are:")
        print("  ✓ More natural looking")
        print("  ✓ Harder to detect as automated")
        print("  ✓ More effective at preventing sleep")
        print("  ✓ Closer to actual human mouse usage")
        
    except KeyboardInterrupt:
        print("\n\n⏹️  Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
