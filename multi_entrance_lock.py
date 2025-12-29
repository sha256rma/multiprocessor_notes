"""
Multi-Entrance Staked Waiting-Room Lock
---------------------------------------

This file implements a toy concurrency *simulation* in Python that mimics
your invented algorithm:

- There is a *critical section* that only a limited number of threads can
  enter per "opening". Threads must pay a "stake" (in concurrency terms
  this could be priority, credits, or tokens).

- Outside the critical section is a very crowded *main waiting room*.
  Threads from four different *entrances* flow into this waiting room.
  Each entrance uses a different admission policy:

    1. FIFO queue
    2. Priority by "stake" (more stake → earlier)
    3. Priority to threads that have already visited the critical section
    4. Mixed policy (random / lottery based on stake)

- There is also a *special waiting room* for "VIP" threads. It has:
    - A hierarchy: only threads with high enough VIP level may enter.
    - A direct link to the critical section.
    - When the critical section opens, a special guide escorts VIP threads
      through the crowded main room so they are not delayed there.

This is NOT a production lock implementation. It is a pedagogical model
you can extend, instrument, or visualize.
"""

from __future__ import annotations

import random
import heapq
from dataclasses import dataclass, field
from typing import List, Optional, Deque, Tuple
from collections import deque


@dataclass(order=True)
class Thread:
    """
    A simulated thread.

    - id: unique integer identifier
    - visits: how many times it has already entered the critical section
    - stake: abstract "currency" used for priority / payment
    - vip_level: 0 = normal, higher value = more special

    In real concurrency, stake could correspond to:
      - dynamic priority
      - number of tickets in a lottery scheduler
      - credits for fair scheduling
    """

    sort_index: int = field(init=False, repr=False)
    id: int
    visits: int = 0
    stake: int = 1
    vip_level: int = 0

    def __post_init__(self) -> None:
        self.sort_index = self.id

    def __str__(self) -> str:
        return f"T{self.id}(stake={self.stake}, visits={self.visits}, vip={self.vip_level})"


class EntrancePolicy:
    """
    Base class for the four entrance behaviors.
    """

    def __init__(self, name: str) -> None:
        self.name = name

    def admit(self, t: Thread) -> None:
        raise NotImplementedError

    def pick_next(self) -> Optional[Thread]:
        raise NotImplementedError

    def __len__(self) -> int:  # for introspection
        raise NotImplementedError


class FifoEntrance(EntrancePolicy):
    """Entrance 1: simple FIFO queue."""

    def __init__(self, name: str) -> None:
        super().__init__(name)
        self.q: Deque[Thread] = deque()

    def admit(self, t: Thread) -> None:
        self.q.append(t)

    def pick_next(self) -> Optional[Thread]:
        if not self.q:
            return None
        return self.q.popleft()

    def __len__(self) -> int:
        return len(self.q)


class StakePriorityEntrance(EntrancePolicy):
    """
    Entrance 2: prioritize threads by stake (more stake → earlier).

    Implemented with a max-heap based on stake.
    """

    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._heap: List[Tuple[int, int, Thread]] = []  # (-stake, id, thread)

    def admit(self, t: Thread) -> None:
        heapq.heappush(self._heap, (-t.stake, t.id, t))

    def pick_next(self) -> Optional[Thread]:
        if not self._heap:
            return None
        _, _, t = heapq.heappop(self._heap)
        return t

    def __len__(self) -> int:
        return len(self._heap)


class FrequentFlyerEntrance(EntrancePolicy):
    """
    Entrance 3: prioritize threads that have already visited the critical section.

    - First-class: threads with visits > 0 (experienced)
    - Second-class: threads with visits == 0 (newcomers)
    """

    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._experienced: Deque[Thread] = deque()
        self._newcomers: Deque[Thread] = deque()

    def admit(self, t: Thread) -> None:
        if t.visits > 0:
            self._experienced.append(t)
        else:
            self._newcomers.append(t)

    def pick_next(self) -> Optional[Thread]:
        if self._experienced:
            return self._experienced.popleft()
        if self._newcomers:
            return self._newcomers.popleft()
        return None

    def __len__(self) -> int:
        return len(self._experienced) + len(self._newcomers)


class LotteryEntrance(EntrancePolicy):
    """
    Entrance 4: lottery-style.

    Each thread contributes `stake` tickets; a random ticket wins.
    This is similar to a *lottery scheduler* in operating systems.
    """

    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._threads: List[Thread] = []

    def admit(self, t: Thread) -> None:
        self._threads.append(t)

    def pick_next(self) -> Optional[Thread]:
        if not self._threads:
            return None
        total = sum(t.stake for t in self._threads)
        r = random.randint(1, total)
        cumulative = 0
        for i, t in enumerate(self._threads):
            cumulative += t.stake
            if r <= cumulative:
                return self._threads.pop(i)
        return None

    def __len__(self) -> int:
        return len(self._threads)


class SpecialWaitingRoom:
    """
    Special waiting room for VIP threads.

    - Only threads with vip_level >= required_vip may enter.
    - They have a "direct link" to the critical section: when the
      critical section opens, they are considered before the main room.
    """

    def __init__(self, required_vip: int = 1) -> None:
        self.required_vip = required_vip
        self._threads: List[Thread] = []

    def admit(self, t: Thread) -> bool:
        if t.vip_level >= self.required_vip:
            self._threads.append(t)
            return True
        return False

    def pick_batch(self, capacity: int) -> List[Thread]:
        """
        Pick up to `capacity` VIP threads to go toward the critical section.
        """
        batch = self._threads[:capacity]
        self._threads = self._threads[capacity:]
        return batch

    def __len__(self) -> int:
        return len(self._threads)


class MainWaitingRoom:
    """
    The super crowded waiting room just outside the critical section.

    Threads flow here from the four entrances. Policies from entrances are
    already applied when they join this room; here we simply queue them.
    """

    def __init__(self) -> None:
        self._q: Deque[Thread] = deque()

    def admit(self, t: Thread) -> None:
        self._q.append(t)

    def pick_next(self) -> Optional[Thread]:
        if not self._q:
            return None
        return self._q.popleft()

    def __len__(self) -> int:
        return len(self._q)


class CriticalSection:
    """
    The critical section itself.

    - `capacity_per_open`: how many threads can enter per "open" event.
    - Threads must provide a stake token to enter (we just decrement stake).
    """

    def __init__(self, capacity_per_open: int = 1, stake_cost: int = 1) -> None:
        self.capacity_per_open = capacity_per_open
        self.stake_cost = stake_cost
        self.current_inside: List[Thread] = []

    def open_and_admit(self, candidates: List[Thread]) -> List[Thread]:
        """
        Admit up to capacity_per_open threads from `candidates`.
        Returns the admitted threads.
        """
        admitted: List[Thread] = []
        for t in candidates:
            if len(admitted) >= self.capacity_per_open:
                break
            if t.stake >= self.stake_cost:
                t.stake -= self.stake_cost
                t.visits += 1
                admitted.append(t)
        self.current_inside = admitted
        return admitted

    def clear(self) -> None:
        """Everybody leaves the critical section (for the next round)."""
        self.current_inside.clear()


class MultiEntranceLockSimulator:
    """
    High-level orchestrator tying together:
    - 4 entrances
    - special waiting room
    - main waiting room
    - critical section

    Use `step_open()` to model one "opening" of the critical section.
    """

    def __init__(self, capacity_per_open: int = 1) -> None:
        self.entrances: List[EntrancePolicy] = [
            FifoEntrance("FIFO"),
            StakePriorityEntrance("Stake-Priority"),
            FrequentFlyerEntrance("Frequent-Flyer"),
            LotteryEntrance("Lottery"),
        ]
        self.special_room = SpecialWaitingRoom(required_vip=2)
        self.main_room = MainWaitingRoom()
        self.cs = CriticalSection(capacity_per_open=capacity_per_open, stake_cost=1)
        self._thread_id_counter = 0

    def new_thread(
        self,
        entrance_index: int,
        stake: int = 1,
        vip_level: int = 0,
        visits: int = 0,
    ) -> Thread:
        """
        Create a new simulated thread and send it through one of the four entrances.
        """
        self._thread_id_counter += 1
        t = Thread(id=self._thread_id_counter, stake=stake, vip_level=vip_level, visits=visits)
        entrance = self.entrances[entrance_index]
        entrance.admit(t)
        return t

    def flow_from_entrances_to_main(self) -> None:
        """
        Move at most one thread from each entrance into the main waiting room.
        This models the crowded paths from the outside world into the big room.
        """
        for entrance in self.entrances:
            t = entrance.pick_next()
            if t is not None:
                self.main_room.admit(t)

    def step_open(self) -> None:
        """
        One full cycle:
        - Move one thread from each entrance into the main waiting room.
        - Critical section "opens":
            1. First, VIP threads from the special waiting room get escorted in.
            2. Remaining capacity is filled from the main waiting room.
        """
        # First, some flow from entrances into the crowded main room.
        self.flow_from_entrances_to_main()

        # Prepare candidate list for this opening.
        candidates: List[Thread] = []

        # Step 1: VIP path — guide them from special room directly to the CS.
        vip_batch = self.special_room.pick_batch(self.cs.capacity_per_open)
        candidates.extend(vip_batch)

        # Step 2: fill the rest from main waiting room.
        while len(candidates) < self.cs.capacity_per_open:
            t = self.main_room.pick_next()
            if not t:
                break
            candidates.append(t)

        # Step 3: CS opens and admits subset based on capacity and stake.
        admitted = self.cs.open_and_admit(candidates)

        # NOTE: threads that were candidates but not admitted would in a
        # real system go back to the waiting room; here we simply drop them
        # or could re-enqueue them if you want to simulate retries.

        # After some imaginary work, clear the CS for the next round.
        self.cs.clear()

        # For didactic purposes we print what happened.
        self._print_step(admitted, vip_batch)

    def _print_step(self, admitted: List[Thread], vip_batch: List[Thread]) -> None:
        print("=== Opening ===")
        print(f"VIP candidates: {[str(t) for t in vip_batch]}")
        print(f"Admitted:       {[str(t) for t in admitted]}")
        print(f"Main waiting:   {len(self.main_room)} threads")
        print(f"Special room:   {len(self.special_room)} VIP threads")
        print("Entrances:", [len(e) for e in self.entrances])
        print()


def demo() -> None:
    """
    Small text-mode demo you can run:

      python multi_entrance_lock.py
    """
    sim = MultiEntranceLockSimulator(capacity_per_open=1)

    # Create some normal threads entering from different policies
    for _ in range(3):
        sim.new_thread(0, stake=1)  # FIFO
        sim.new_thread(1, stake=random.randint(1, 5))  # stake-priority
        sim.new_thread(2, stake=1, visits=random.randint(0, 2))  # frequent-flyer
        sim.new_thread(3, stake=random.randint(1, 3))  # lottery

    # Create some VIP threads that go straight to special waiting room
    for _ in range(2):
        t = sim.new_thread(0, stake=5, vip_level=2)
        # move VIPs immediately to special room instead of main room
        sim.special_room.admit(t)

    # Run a few openings
    for _ in range(5):
        sim.step_open()


if __name__ == "__main__":
    demo()


