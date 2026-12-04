# Redis Memory Analysis

A lightweight Python troubleshooting tool accompanying the **Redis and Memory** article series.

## Features

- Inspect Redis memory usage and the configured memory limit.
- Compare process RSS with total system memory.
- Examine allocator metrics, fragmentation and RSS overhead.
- Inspect peak memory and Copy-On-Write metrics.
- Query multiple Redis nodes using a single YAML configuration.

The tool uses read-only INFO commands (MEMORY, REPLICATION and PERSISTENCE). It does not modify Redis data or server configuration.

## Installation

Download this repository or clone it:

```bash
git clone https://github.com/salzanoa/redis-memory-analysis.git
cd redis-memory-analysis
python -m pip install -r requirements.txt
```

## Configuration

Edit `info_server.yml` to match your Redis deployments. Multiple deployments can belong to the same environment. The included hostnames and credentials are examples only.

Keep real credentials and infrastructure details out of Git. The supplied script reads authentication settings from the local YAML file; it does not integrate with a secrets manager. Enable TLS when required by your deployment.

The Redis user must be authorized to execute INFO.

## Usage

```bash
python checkMemory.py --help
python checkMemory.py -c cluster01 -i
python checkMemory.py -c cluster01
```

The script connects directly to each configured node, including standalone instances and replicated deployments.

## Interpreting the results

- `pct_redis_used`: used_memory / maxmemory × 100. This is an indicative comparison, not an exact measure of eviction-accounted memory. A zero maxmemory produces N.A.
- `pct_redis_rss_used`: used_memory_rss / total_system_memory × 100. This is process RSS relative to total system memory, not overall host memory utilization or available RAM.
- Allocator byte differences and ratios help distinguish fragmentation, allocator overhead and other RSS overhead. mem_fragmentation_ratio is not a pure fragmentation measure.
- Copy-On-Write metrics are reported separately from the main Redis process RSS.
- Missing metrics are displayed as N.A. Availability depends on Redis version and configuration.

This tool is intended for ad hoc troubleshooting rather than continuous monitoring. Validate it in your environment before operational use.

## References

- [Redis INFO command](https://redis.io/docs/latest/commands/info/)
- [Redis persistence](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/)
- [Redis eviction](https://redis.io/docs/latest/develop/reference/eviction/)

## License

MIT. See [LICENSE](LICENSE).
