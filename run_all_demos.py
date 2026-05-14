"""
Run All Demos
=============
Interactive menu to run individual demos or all demos sequentially.
"""

import sys
from helpers import banner, info, warn

from demos import (
    demo1_multi_region_write,
    demo2_regional_read_routing,
    demo3_latency_comparison,
    demo4_conflict_resolution,
    demo5_consistency_levels,
    demo6_failover_simulation,
    demo7_global_distribution,
)

DEMOS = [
    ("1", "Multi-Region Write", demo1_multi_region_write),
    ("2", "Regional Read Routing", demo2_regional_read_routing),
    ("3", "Latency Comparison", demo3_latency_comparison),
    ("4", "Conflict Resolution (LWW)", demo4_conflict_resolution),
    ("5", "Consistency Levels", demo5_consistency_levels),
    ("6", "Failover Simulation", demo6_failover_simulation),
    ("7", "Global Data Distribution", demo7_global_distribution),
]


def show_menu():
    """Display the interactive menu."""
    banner("Azure Cosmos DB – Multi-Region Read/Write Demo Suite")

    import config
    info(f"Endpoint : {config.COSMOS_ENDPOINT[:50]}…")
    info(f"Database : {config.DATABASE_NAME}")
    info(f"Regions  : {', '.join(config.REGIONS)}")
    print()

    print("  Choose a demo to run:\n")
    for num, name, _ in DEMOS:
        print(f"    [{num}]  {name}")
    print("    [A]  Run ALL demos sequentially")
    print("    [S]  Setup database & container")
    print("    [D]  Seed sample data")
    print("    [C]  Cleanup (delete database)")
    print("    [Q]  Quit")
    print()


def run_demo(module):
    """Run a single demo module's run() function."""
    try:
        module.run()
    except Exception as exc:
        warn(f"Demo failed: {exc}")
        import traceback
        traceback.print_exc()


def main():
    # If a demo number is passed as CLI arg, run it directly
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        if arg == "all" or arg == "a":
            for _, _name, module in DEMOS:
                run_demo(module)
            return
        for num, _name, module in DEMOS:
            if arg == num:
                run_demo(module)
                return
        print(f"Unknown demo: {arg}")
        sys.exit(1)

    # Interactive menu
    while True:
        show_menu()
        choice = input("  Enter choice: ").strip().lower()

        if choice == "q":
            info("Goodbye!")
            break
        elif choice == "a":
            for _, name, module in DEMOS:
                run_demo(module)
        elif choice == "s":
            from setup_database import main as setup_main
            setup_main()
        elif choice == "d":
            from seed_data import main as seed_main
            seed_main()
        elif choice == "c":
            from cleanup import main as cleanup_main
            cleanup_main()
        else:
            matched = False
            for num, name, module in DEMOS:
                if choice == num:
                    run_demo(module)
                    matched = True
                    break
            if not matched:
                warn(f"Invalid choice: '{choice}'")

        print()
        input("  Press Enter to return to the menu…")


if __name__ == "__main__":
    main()
