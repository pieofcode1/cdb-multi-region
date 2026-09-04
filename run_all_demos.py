"""
Run All Demos
=============
Interactive menu to run individual demos or all demos sequentially.
"""

import sys
from collections.abc import Callable
from types import ModuleType

from helpers import banner, info, warn

DemoTarget = ModuleType | Callable[[], None]
DemoList = list[tuple[str, str, DemoTarget]]


def _cosmos_demos() -> DemoList:
    from demos.cosmosdb import (
        demo1_multi_region_write,
        demo2_regional_read_routing,
        demo3_latency_comparison,
        demo4_conflict_resolution,
        demo5_consistency_levels,
        demo6_failover_simulation,
        demo7_global_distribution,
    )

    return [
        ("1", "Multi-Region Write", demo1_multi_region_write),
        ("2", "Regional Read Routing", demo2_regional_read_routing),
        ("3", "Latency Comparison", demo3_latency_comparison),
        ("4", "Conflict Resolution (LWW)", demo4_conflict_resolution),
        ("5", "Consistency Levels", demo5_consistency_levels),
        ("6", "SDK Failover Simulation", demo6_failover_simulation),
        ("7", "Global Data Distribution", demo7_global_distribution),
    ]


def _documentdb_demos() -> DemoList:
    from demos.documentdb.dr import DEMOS

    return list(DEMOS)


def show_menu(service: str, demos: DemoList) -> None:
    """Display the interactive menu."""
    if service == "cosmos":
        from demos.cosmosdb import config

        banner("Azure Cosmos DB - Active-Active Multi-Region Demo Suite")
        info(f"Endpoint : {config.COSMOS_ENDPOINT[:50]}...")
        info(f"Database : {config.DATABASE_NAME}")
        info(f"Regions  : {', '.join(config.REGIONS)}")
    else:
        from demos.documentdb.config import load_documentdb_config

        config = load_documentdb_config()
        banner("Azure DocumentDB - Active-Passive Multi-Region Demo Suite")
        info(f"Primary : {config.primary_cluster}")
        info(f"Replica : {config.replica_cluster}")
    print()

    print("  Choose a demo to run:\n")
    for num, name, _ in demos:
        print(f"    [{num}]  {name}")
    if service == "documentdb":
        print("    [A]  Run all non-destructive demos (1-3)")
    else:
        print("    [A]  Run ALL demos sequentially")
        print("    [S]  Setup database & container")
        print("    [D]  Seed sample data")
        print("    [C]  Cleanup (delete database)")
    print("    [Q]  Quit")
    print()


def run_demo(target: DemoTarget) -> None:
    """Run a demo module or callable."""
    try:
        if callable(target):
            target()
        else:
            target.run()
    except Exception as exc:  # pylint: disable=broad-exception-caught
        warn(f"Demo failed: {exc}")
        import traceback
        traceback.print_exc()


def _run_cli(service: str, arg: str, demos: DemoList) -> None:
    if arg in ("all", "a"):
        selected = demos[:3] if service == "documentdb" else demos
        for _, _name, target in selected:
            run_demo(target)
        return
    for number, _name, target in demos:
        if arg == number:
            run_demo(target)
            return
    print(f"Unknown {service} demo: {arg}")
    raise SystemExit(1)


def main() -> None:
    args = [arg.lower() for arg in sys.argv[1:]]
    service = args.pop(0) if args and args[0] in ("cosmos", "documentdb") else "cosmos"
    demos = _documentdb_demos() if service == "documentdb" else _cosmos_demos()

    if args:
        _run_cli(service, args[0], demos)
        return

    if len(sys.argv) == 1:
        choice = input("Select service: [C] Cosmos DB, [D] Azure DocumentDB: ").strip().lower()
        if choice == "d":
            service = "documentdb"
            demos = _documentdb_demos()
        elif choice not in ("", "c"):
            warn(f"Invalid service: '{choice}'")
            return

    while True:
        show_menu(service, demos)
        choice = input("  Enter choice: ").strip().lower()

        if choice == "q":
            info("Goodbye!")
            break
        if choice == "a":
            selected = demos[:3] if service == "documentdb" else demos
            for _, _name, target in selected:
                run_demo(target)
        elif choice == "s" and service == "cosmos":
            from setup_database import main as setup_main
            setup_main()
        elif choice == "d" and service == "cosmos":
            from seed_data import main as seed_main
            seed_main()
        elif choice == "c" and service == "cosmos":
            from cleanup import main as cleanup_main
            cleanup_main()
        else:
            matched = False
            for number, _name, target in demos:
                if choice == number:
                    run_demo(target)
                    matched = True
                    break
            if not matched:
                warn(f"Invalid choice: '{choice}'")

        print()
        input("  Press Enter to return to the menu...")


if __name__ == "__main__":
    main()
