# repo-status example

- [example-report.html](example-report.html): the dashboard built from the `busy` test fixture (made-up data). Download it and open it from disk.
- [screenshots/](screenshots): each area in light and dark themes, and the overview on a phone.

Regenerate from `skills/repo-status`:

```sh
python3 scripts/render.py --snapshot tests/fixtures/busy/snapshot.json --analysis tests/fixtures/busy/analysis.json --previous tests/fixtures/busy/previous.json --out /tmp/example && cp /tmp/example/report.html ../../docs/repo-status/example-report.html
(cd frontend && bun run screenshots)
```
