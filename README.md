# my-scholastic-book-fair 📚

A small curated reading feed.

- `feeds.opml`: the source list. Add a source by adding one `<outline type="rss" ... xmlUrl="..."/>` line. Pushing a change re-runs the fetch.
- `.github/workflows/fetch-feeds.yml`: runs daily and pulls every feed.
- `items.json`: posts from the last 28 days (title, link, source, date, short summary).
- `feed_status.json`: which feeds worked on the last run.

Every Sunday a scheduled Claude task reads `items.json`, picks the 3–5 best posts, adds them to `queue.json` and emails a short digest.

- `queue.json`: picks waiting to go to Instapaper. Pushing a change runs `.github/workflows/send-to-instapaper.yml`, which adds each one through Instapaper's API with its real title.
- `sent_log.json`: everything already sent. The curation task checks it so nothing is sent twice. Set `"resend": true` on a queue item to send it again anyway.
- Needs repo secrets `INSTAPAPER_USERNAME` and `INSTAPAPER_PASSWORD`. Failed items stay in the queue and retry on the next run (or run the workflow by hand from the Actions tab).
