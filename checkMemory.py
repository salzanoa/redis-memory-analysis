import argparse
import sys
from pathlib import Path

import redis
import yaml

CONFIG_FILE = "infoServers.yml"

def stat_value(info, key):
    return info.get(key, "N.A.")


def stat_pct(info, key_num, key_den):
    numerator = info.get(key_num)
    denominator = info.get(key_den)
    if numerator is None or denominator in (None, 0):
        return "N.A."
    return f"{numerator / denominator * 100:.2f}%"


def stat_bool(info, key):
    value = info.get(key)
    if value in (0, 1):
        return bool(value)
    return "N.A."


def format_bytes(value):
    if value is None or value == "N.A.":
        return "N.A."
    for unit in ["B", "KiB", "MiB", "GiB", "TiB"]:
        if abs(value) < 1024 or unit == "TiB":
            return f"{value:.2f} {unit}"
        value /= 1024


def print_metric(label, value):
    print(f"{label + ':':<26} {value}")


def main():
    parser = argparse.ArgumentParser(
        description="Redis memory troubleshooting tool"
    )
    parser.add_argument("-c", "--cluster", required=True,
                        help="Redis deployment name")
    parser.add_argument("-i", "--info", action="store_true",
                        help="Display deployment configuration")
    args = parser.parse_args()

    config_file = Path(__file__).resolve().parent / CONFIG_FILE
    try:
        with config_file.open(encoding="utf-8") as file:
            config = yaml.safe_load(file)
        cluster = config["redis_clusters"][args.cluster]
        description = cluster["description"]
        environment = cluster["environment"]
        authentication = cluster["authentication"]
        connection = cluster["connection"]
        ssl_config = cluster["ssl"]
        nodes = cluster["nodes"]
        if not isinstance(nodes, list) or not nodes:
            raise ValueError("nodes must be a non-empty list")
    except (OSError, yaml.YAMLError, KeyError, TypeError, ValueError) as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return 1

    print("Redis Memory Troubleshooting Tool")
    print("https://redis.io/docs/latest/commands/info/")
    print(f"Cluster:     {args.cluster}")
    print(f"Description: {description}")
    print(f"Environment: {environment}")

    if args.info:
        print(f"SSL enabled: {ssl_config['enabled']}")
        for node in nodes:
            print(f"  {node['host']}:{node['port']}")
        return 0

    exit_code = 0
    for node in nodes:
        host = node["host"]
        port = node["port"]
        try:
            with redis.Redis(
                host=host, port=port,
                username=authentication["username"],
                password=authentication["password"],
                socket_timeout=connection["socket_timeout"],
                socket_connect_timeout=connection["socket_connect_timeout"],
                decode_responses=connection["decode_responses"],
                ssl=ssl_config["enabled"]
            ) as client:
                replication_info = client.info("replication")
                memory_info = client.info("memory")
                persistence_info = client.info("persistence")

            print("=" * 90)
            print(f">>> {host}:{port} - Role: {stat_value(replication_info, 'role')}")
            print("=" * 90)

            print("\n--- REDIS MEMORY ---\n")
            for key in ("used_memory", "maxmemory"):
                print_metric(key, format_bytes(memory_info.get(key)))
            print_metric("maxmemory_policy", stat_value(memory_info, "maxmemory_policy"))
            print_metric("pct_redis_used", stat_pct(memory_info, "used_memory", "maxmemory"))

            print("\n--- PROCESS MEMORY ---\n")
            for key in ("used_memory_rss", "total_system_memory"):
                print_metric(key, format_bytes(memory_info.get(key)))
            print_metric("pct_redis_rss_used", stat_pct(
                memory_info, "used_memory_rss", "total_system_memory"))

            print("\n--- ALLOCATOR MEMORY ---\n")
            print_metric("mem_allocator", stat_value(memory_info, "mem_allocator"))
            for key in ("allocator_allocated", "allocator_active", "allocator_resident"):
                print_metric(key, format_bytes(memory_info.get(key)))

            print("\n--- FRAGMENTATION AND OVERHEAD ---\n")
            for prefix in ("allocator_frag", "allocator_rss", "rss_overhead"):
                print_metric(prefix + "_bytes", format_bytes(memory_info.get(prefix + "_bytes")))
                print_metric(prefix + "_ratio", stat_value(memory_info, prefix + "_ratio"))

            print("\n--- OVERALL RSS OVERHEAD ---\n")
            print_metric("mem_fragmentation_bytes", format_bytes(memory_info.get("mem_fragmentation_bytes")))
            print_metric("mem_fragmentation_ratio", stat_value(memory_info, "mem_fragmentation_ratio"))

            print("\n--- MEMORY PEAK ---\n")
            print_metric("used_memory_peak", format_bytes(memory_info.get("used_memory_peak")))
            print_metric("used_memory_peak_perc", stat_value(memory_info, "used_memory_peak_perc"))

            print("\n--- COPY-ON-WRITE ---\n")
            for key in ("rdb_bgsave_in_progress", "aof_rewrite_in_progress"):
                print_metric(key, stat_bool(persistence_info, key))
            for key in ("current_cow_size", "rdb_last_cow_size", "aof_last_cow_size"):
                print_metric(key, format_bytes(persistence_info.get(key)))
            print()

        except redis.exceptions.RedisError as error:
            print(f"ERROR: {host}:{port} - {error}", file=sys.stderr)
            exit_code = 1

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
