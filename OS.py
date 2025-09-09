import time
import heapq

# --- Configuration Constants ---
# Weights for the priority calculation formula
W_URGENCY = 10
W_WAIT_TIME = 1.5
W_RESOURCE = 5

# Urgency scores mapping
URGENCY_SCORES = {
    1: 100,  # Level 1 (Emergency)
    2: 50,   # Level 2 (Urgent)
    3: 10    # Level 3 (Elective)
}

# --- Classes ---

class Surgery:
    """Represents a single surgical case."""
    def __init__(self, case_id, urgency_level, initial_wait_weeks, duration_hours, needs_special_resource=False):
        self.case_id = case_id
        self.urgency_level = urgency_level
        self.wait_weeks = initial_wait_weeks
        self.duration_hours = duration_hours
        self.needs_special_resource = needs_special_resource
        self.remaining_time = duration_hours
        self.priority = 0
        self.calculate_priority()

    def calculate_priority(self):
        """Calculates the priority score based on the formula."""
        urgency_score = URGENCY_SCORES.get(self.urgency_level, 0)
        resource_factor = 1 if self.needs_special_resource else 0

        self.priority = (W_URGENCY * urgency_score) + \
                        (W_WAIT_TIME * self.wait_weeks) + \
                        (W_RESOURCE * resource_factor)

    def age_one_week(self):
        """Increments the waiting time and recalculates priority."""
        self.wait_weeks += 1
        self.calculate_priority()

    def __lt__(self, other):
        """Allows comparison for the priority queue (higher priority value is better)."""
        return self.priority > other.priority

class OperatingRoom:
    """Represents a single operating room."""
    def __init__(self, or_id):
        self.or_id = or_id
        self.current_surgery = None
        self.is_busy = False

    def assign_surgery(self, surgery):
        """Assigns a surgery to this OR."""
        self.current_surgery = surgery
        self.is_busy = True
        print(f"  [OR {self.or_id}] Now performing: {surgery.case_id} (Duration: {surgery.duration_hours}h, Prio: {surgery.priority:.1f})")

    def free_or(self):
        """Frees the OR when a surgery is complete or pre-empted."""
        completed_surgery = self.current_surgery
        self.current_surgery = None
        self.is_busy = False
        return completed_surgery

class Scheduler:
    """Manages the ORs and the waiting list of surgeries."""
    def __init__(self, num_ors):
        self.operating_rooms = [OperatingRoom(i + 1) for i in range(num_ors)]
        self.waiting_list = []  # A min-heap (inverted) will act as a max-priority queue
        self.simulation_time = 0  # in hours

    def add_surgery_to_waiting_list(self, surgery):
        """Adds a new surgery to the waiting list (priority queue)."""
        heapq.heappush(self.waiting_list, surgery)
        print(f"[QUEUE] Added to waiting list: {surgery.case_id} (Urgency: {surgery.urgency_level}, Prio: {surgery.priority:.1f})")

    def run_simulation_step(self):
        """Runs a single hour of the simulation."""
        self.simulation_time += 1
        print(f"\n--- Time: {self.simulation_time:02d}:00 ---")

        # 1. Update progress on ongoing surgeries
        for room in self.operating_rooms:
            if room.is_busy:
                room.current_surgery.remaining_time -= 1
                if room.current_surgery.remaining_time <= 0:
                    completed = room.free_or()
                    print(f"  [OR {room.or_id}] FINISHED: {completed.case_id}")

        # 2. Apply aging every 24 hours (roughly one day)
        if self.simulation_time % 24 == 0:
            print("[AGING] Applying weekly aging to waiting list...")
            for surgery in self.waiting_list:
                surgery.age_one_week()
            # Re-heapify since priorities have changed
            heapq.heapify(self.waiting_list)


        # 3. Schedule new surgeries into free ORs
        self.schedule_surgeries()

    def schedule_surgeries(self):
        """Assigns the highest-priority surgeries to available ORs."""
        free_ors = [room for room in self.operating_rooms if not room.is_busy]
        for room in free_ors:
            if self.waiting_list:
                next_surgery = heapq.heappop(self.waiting_list)
                room.assign_surgery(next_surgery)

    def handle_emergency(self, emergency_surgery):
        """Handles the arrival of a Level 1 emergency case."""
        print(f"\n>> EMERGENCY! {emergency_surgery.case_id} (Prio: {emergency_surgery.priority:.1f}) requires immediate attention! <<")

        # Attempt to find a free OR first
        free_or = next((room for room in self.operating_rooms if not room.is_busy), None)
        if free_or:
            print("  [SYSTEM] Assigning emergency to free OR.")
            free_or.assign_surgery(emergency_surgery)
            return

        # If no OR is free, find one to pre-empt (lowest priority elective surgery)
        preempt_candidate = None
        for room in self.operating_rooms:
            # Only elective surgeries can be pre-empted
            if room.current_surgery.urgency_level == 3:
                if preempt_candidate is None or room.current_surgery.priority < preempt_candidate.current_surgery.priority:
                    preempt_candidate = room

        if preempt_candidate:
            print(f"  [SYSTEM] Pre-empting surgery in OR {preempt_candidate.or_id}...")
            preempted_surgery = preempt_candidate.free_or()
            # Give the pre-empted surgery a priority boost and add it back to the list
            preempted_surgery.priority += 50
            print(f"  [QUEUE] Rescheduling: {preempted_surgery.case_id} with boosted priority.")
            self.add_surgery_to_waiting_list(preempted_surgery)

            # Assign the emergency case
            preempt_candidate.assign_surgery(emergency_surgery)
        else:
            print("  [SYSTEM] All ORs busy with urgent/emergency cases. Placing emergency at front of queue.")
            self.add_surgery_to_waiting_list(emergency_surgery)


# --- Main Simulation ---
if __name__ == "__main__":
    # Initialize the scheduler with 2 operating rooms
    scheduler = Scheduler(num_ors=2)

    # Add initial surgeries to the waiting list
    scheduler.add_surgery_to_waiting_list(Surgery("Elective Knee Replacement", 3, 3, 4))
    scheduler.add_surgery_to_waiting_list(Surgery("Urgent Appendectomy", 2, 0, 2))
    scheduler.add_surgery_to_waiting_list(Surgery("Elective Cataract Surgery", 3, 2, 1))
    scheduler.add_surgery_to_waiting_list(Surgery("Elective Hernia Repair", 3, 1, 3))

    # Run simulation for a few hours
    for _ in range(2):
        scheduler.run_simulation_step()

    # An emergency arrives!
    emergency = Surgery("Trauma Patient", 1, 0, 3)
    scheduler.handle_emergency(emergency)

    # Continue the simulation
    for _ in range(10):
        scheduler.run_simulation_step()

    print("\n--- Simulation Ended ---")