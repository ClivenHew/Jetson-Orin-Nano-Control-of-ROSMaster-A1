import time


#Optional local menu (start with: ros2 run rosmaster_control main --menu).
#Lets you test every case from a terminal on the Jetson without the webserver,
#in the same style as the S9 HP menu. Commands go into the same queue as the webserver's.
def terminal_menu(commandQueue, stopEvent, exitEvent):
    while not exitEvent.is_set():
        print("\n--- ROSMASTER A1 Menu ---")
        print("100: Drive (speed, steering) for 1 second")
        print("110: Stop")
        print("120: Move a distance")
        print("200: Buzzer on")
        print("210: Buzzer off")
        print("300: Set servos")
        print("400: Camera view (colour / depth / off)")
        print("900: Print readings")
        print("999: Restart (stop and re-check the robot)")
        print("1000: Exit program")

        try:
            choice = input("Enter your choice: ").strip()
            command = {"case": choice, "id": f"menu-{time.time():.0f}", "source": "menu"}

            if choice == "100":
                command["linear"] = float(input("Speed m/s (negative = reverse): "))
                command["angular"] = float(input("Steering rad/s (positive = left): "))
                #Repeat for 1 second like the dashboard does, then let the watchdog stop it
                for _ in range(10):
                    commandQueue.put(dict(command, receivedAt = time.monotonic()))
                    time.sleep(0.1)
                continue

            elif choice == "110":
                #Stop acts at once, even while a move is running
                stopEvent.set()

            elif choice == "120":
                command["distance"] = float(input("Distance m (negative = reverse): "))
                command["speed"] = float(input("Speed m/s: "))

            elif choice == "300":
                command["s1"] = int(input("S1 (0-180): "))
                command["s2"] = int(input("S2 (0-100): "))

            elif choice == "400":
                command["view"] = input("View (colour / depth / off): ").strip()

        except (ValueError, EOFError):
            print("Invalid input.")
            continue

        command["receivedAt"] = time.monotonic()
        commandQueue.put(command)
        time.sleep(0.5)
