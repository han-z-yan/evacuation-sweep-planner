# rust_app: desktop version of the full model (optional)

A native desktop window, written in Rust with egui, for the **full two-pass model** in
`sweep_model.py`. Added to the repo on Dec 11 from `evacuation-sweep.zip`, unchanged.

**What it is.** A line-by-line port of `sweep_model.py`:
- quick look, then thorough check (detection target P_q, all-clear threshold eps)
- sensors, gear, thermal camera, communication failure
- trying every plan or greedy + improvement, with lower bounds
- the stress test and the sensitivity table

It has its own window for editing rooms, points, hallway pieces (including `blocked`),
responders and parameters. It can load Figure 1a or 1b and save the building as `building.json`.

**What it is not.** It is **not** the basic model (`basic_model.py`) that the group
decided to use on Dec 4. It knows nothing about the harm-first planner, carrying people
out, the built-in scenarios, the best number of firefighters, or the blocked-hallway
comparison. Its numbers should match `python sweep_model.py`, not the visualizer. Every
parameter is a placeholder, as in the Python code.

**Not tested on the project Mac.** Rust is not installed there, so this code has not
been built or run as part of the project. The Python code is unchanged by it.

## Run it

Install Rust from https://rustup.rs, then:

```
cd rust_app
cargo run --release
```

The first build downloads the libraries listed in `Cargo.lock` and takes a few minutes.
