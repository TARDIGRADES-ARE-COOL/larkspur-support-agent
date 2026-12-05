# These files run inside Sierra's tau2-bench, not in this project, so this project's pytest must not collect them.
collect_ignore_glob = ["gated_auth/*"]
