# Known failure: CPU 200% without timing fix

CPU overclocking is allowed as performance headroom.

However, CPU 200% by itself is not a valid 60fps patch if it makes the game logic run faster.

Failure pattern:

- CPU clock: 200%
- Emulation speed: 100%
- Unique frames: about 2x
- Game timer: about 2x
- Car distance: about 2x

Conclusion:

This is not a valid 60fps patch.
This indicates that render/update/timing are still coupled.

Next action:

Keep CPU 200% if needed for performance.
Search for and patch:

- game timer increment
- physics delta
- car position integration
- race progression timer
- animation step