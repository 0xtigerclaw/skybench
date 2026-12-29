# Publishing SkyBench results

A merge to main that changes results, the job application harness, or these templates starts [the publishing workflow](https://github.com/0xtigerclaw/skybench/actions/workflows/huggingface.yml). Its manual Run workflow button also publishes the current main branch. Pull requests cannot publish. Edit these sources in GitHub since the workflow replaces managed files on the Hub.

- Official job applications come from the generated website tables and the published cost CSV. The four report-only Freefall rows stay off the leaderboard.
- Validated job application batches in results/community and results/reproduced use seeds 2, 4 and 5. Their inclusion on the Hub is independent of the curated website list. The Space shows the operating system and labels independent reproductions. Booking tasks are outside this release.
- The build checks the site, grades each run, builds five dataset configurations, and verifies the Space against the same snapshot. Only the generated dataset and Space folders are passed to the publisher. Each destination uses its own Hugging Face Trusted Publisher rule for 0xtigerclaw/skybench on main with workflow filename huggingface.yml.
- Uploads are sequential. If a write fails, inspect the workflow and run it again from main to reconcile both destinations. Unmanaged Hub files are preserved. The final job checks public file contents, the running Space and dataset viewer counts. Viewer indexing can lag.

## Local checks

Use a clean checkout, Python 3.12 with hub/requirements.txt and Node.js. The build creates hub/dist and refuses to overwrite an earlier build. Move that directory aside before repeating the build.

    python -m unittest discover tests
    python cloud/publish.py
    python skybench.py table
    python -B hub/build.py
    python -B hub/verify.py
    node --check hub/dist/space/app.js
    node hub/check.cjs

After a release, use the workflow artifact as hub/dist and run python hub/live.py to compare it with both public destinations.
