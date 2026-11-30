# Performance protocol

Record thresholds before execution for both one and five concurrent users: read-loan p95 ≤ 500 ms and unexpected failures < 1%. A loan detail read is a synchronous desk action. A half-second local response budget leaves time for browser rendering and the <1% error budget catches unstable reads. An unexpected failure is a non-200, wrong loan ID, or wrong loan state.

Use the same API commit, host, PostgreSQL database, seeded loan and 100 ms pacing. Run each configuration twice for 65 seconds with constant VUs and a read-only workload. Login is setup; compute read throughput from completed read checks over 65 seconds and p95 from the dedicated read metric. Record versions, limits, p95 in milliseconds, read requests/s, failure percentage, and gate verdict per run. Execute each run sequentially.
