# Four-slot comparison

The [isolated worker override](../../load_tests/lab.sh) increases prefork concurrency from two to four for D only. Four is the upper bound supported by the existing deployment validation. More sleeping jobs can overlap within the same one-CPU, 768 MiB cap. Application images, defaults, polling, scheduling draws and admission rules stayed fixed. The main deployment retains two slots.

The [paired table](../../evidence/phase-11/comparison.md) shows a 47.86% reduction in makespan, 52.54% reduction in mean queue waiting and 91.80% increase in completed jobs per minute. Mean processing stayed near 59.44 seconds. Each run consumed within one second of the 2,971 scheduled slot seconds in total. Peak ready depth changed by only two because the initial burst filled the queue rapidly.

The same 29 initial requests were throttled by count in each run. Faster drainage reduced successful polls from 7,423 to 3,894. That smaller denominator explains why HTTP errors increased from 0.380% to 0.711% with zero additional failures. The first-attempt p95 also fell, but the comparison has one run per condition. Initial API timing is sensitive to host activity and the mix of 429s and 202s. Do not attribute all latency variation to worker count.

Extra processes can consume memory and database connections. Sampled sessions increased from nine to ten. Peak project memory fell in these samples, which does not establish savings. This simulated sleep-heavy workload cannot justify the same setting for CPU or GPU rendering. Re-test real resource use before changing ordinary deployment defaults.
