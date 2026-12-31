# Optional agent launcher

Copy the four files in [assets/extras](../assets/extras) to the lab's
`extras/` directory. Merge existing adapters deliberately. Keep the lab
independent of TB3 at import time, during local replay and for both native
controls. Do not symlink or import from a sibling checkout.

1. In [stage_med.py](../assets/extras/stage_med.py), replace the visit-links
   example settings with the group, task ID, title, question, protocol and
   solver setup for the public synthetic task. The task ID names the directory
   under `tasks/`. Keep the original task and verifier untouched.
2. `SOLVER_SETUP` runs after the generated TB3 Dockerfile. Copy only the
   required public inputs from the solver context into `/app`. Check for
   task-specific runtime needs or conflicting Compose files before adapting
   the example. Preserve the Codex preflight, restricted solver, pinned
   proxy, init and separate offline verifier. Never include credentials,
   private scans, solutions or reference answers in the solver context.
3. Ignore `.local/` and `jobs/` in Git. Document the commands below, model
   defaults, auth, required images, receipt locations and failure behavior
   in the lab README. Keep the standalone snapshot command available.
4. In a clean checkout without TB3, run the offline tests and default preview.
   Confirm the printed command selects the correct task, Codex, model and
   effort with zero retries. With TB3 available, preview its route and run
   `med --root WORKSPACE check` on the printed workspace. Compare the
   instruction, solver inputs, oracle and checker with the native task.
   A preview does not test Docker, authentication or inference.

## Commands from the lab root

```sh
uv run --frozen python -m unittest extras.test_run_agent
uv run --frozen python -m extras.run_agent
uv run --frozen python -m extras.run_agent --backend harbor
uv run --frozen python extras/stage_med.py .local/med-v1
```

The launcher previews by default. Only add `--execute` for a separately
authorized trial. Follow TB3's local Codex launch rulebook for quota,
route qualification and evidence. A spin-out never authorizes a model call.

- With `../tb3/.venv/bin/med` or an explicit `TB3_ROOT`, the launcher uses
  the checkout's matching Harbor, default Colima, solver base and local
  proxy image. It stages a fresh diagnostic task, builds and pins the
  solver and uses a temporary copy of the Codex login. Check `outcome`
  in `.local/agent/trial-*/result.json`. A staged solver changes the task
  checksum. Run controls against that exact copy for corresponding evidence.
- Without the sibling CLI, plain Harbor runs the native task through uvx
  using the selected Docker context and Harbor credentials. Inspect trial
  exceptions and rewards in `jobs/`. A configuration or launch failure
  stops the selected route. Never resubmit via a second backend on failure.

The default is `--model openai/gpt-6.3-astra --effort medium`. Use
`--backend tb3` or `--backend harbor` to require one route. Preserve each
lab's declared task timeouts. Public exercises demonstrate delivery only.
