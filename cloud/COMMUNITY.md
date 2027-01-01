# Publishing accepted results

Merge the reviewed PR into main with complete new JSON files in `results/community/` and a regenerated `RESULTS.md`. Keep separate versions, models, platforms and billing arrangements in complete batches. The [release workflow](../.github/workflows/community.yml) uses GitHub’s associated merged PR and compares each new blob with the reviewed version. Direct commits, edits to existing runs and PRs without new scores do not announce anything. Earlier PRs 2, 3 and 6 keep their hand-written pages.

The bot records each PR’s filenames in `cloud/accepted/`. The site generator reads those lists and regrades the original files. A PR can include multiple setups. Each page, PNG and SVG has its own stable URL. The graphic is a snapshot. Rebuilding the site later does not redraw it. The study, manual pages and community results remain distinct. Job application, Parachute booking and The Planted Line each have a separate community view.

The workflow checks out main, uses the repository token, pushes only generated files and explicitly requests a Pages build from `main/docs`. It checks the public board, run log, data, sharing controls and every new page, PNG and badge before posting. A hidden marker on the bot's comment prevents duplicate announcements. No personal access token or X credentials are needed.

## SkyIndex

After publishing the SkyBench assets, the index job reads the accepted filenames, confirms the merged blobs and resolves the public project URL from the PR description. Use the repository field in the PR template. Legacy PRs can use one GitHub project link whose repository name matches the agent ID. A private, missing, ambiguous or post-merge edited description produces a workflow warning and a general directory link. Review those cases manually. The workflow never downloads the submitted agent code.

Each public repository gets at most one full-index row, even across multiple setups. Existing entries retain their metadata. The bot uses the submitted platforms and model names, flags local inference only for offline runs, and leaves undocumented capabilities unknown. The index job regenerates the README and page, runs the filter checks and pushes the three generated files to SkyIndex main without force. The final push step alone receives the dedicated `SKYINDEX_DEPLOY_KEY` Actions secret. This key grants write access only to `0xtigerclaw/skydive-alternatives`. Keep the key out of PR checks. The announcement job verifies the linked live directory and its versioned project data before posting.

## Verification and recovery

- **Run workflow** on main with a blank input replays PR 6 on the runner. It checks the existing Fasty URLs, renders both versions, previews the index addition, verifies Atlas already exists and tests SSH access with `git push --dry-run`. Temporary files are never published. No comments are sent.
- If SkyIndex or the comment is missing, enter the merged PR number in **Run workflow** on main. This skips the SkyBench release and retries indexing and announcement. It verifies the reviewed file list, published results and live files again. Only the announcement job has PR write access. If another push updated SkyIndex during a build, retry to rebuild from the new main.
- If publishing fails, inspect the failed step and the PR timeline. After fixing the problem, use **Re-run failed jobs** on the original push. It uses the original PR and the latest main. The job reuses any committed assets and skips an existing announcement.
- For a local rebuild, run `python3 cloud/publish.py`. To intentionally redraw a specific automated graphic, install Playwright Core 1.58.2 in a temporary npm prefix and run `NODE_PATH=<prefix>/node_modules python3 cloud/publish.py --render <PR-number>` with Chrome available. Review the changed graphic before publishing.
