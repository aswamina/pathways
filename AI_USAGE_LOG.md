# AI Usage Log

How I used AI tools on this build: what I asked for, what came back, and where I accepted, questioned, or redirected it.

Tags: **Accepted** (used as-is after review) · **Refined** (kept the idea, changed details) · **Redirected** (rejected the output and did something else)

| #   | Time         | Tool / role            | What I asked for                                         | What the AI produced                                                    | What I did and why                                                                                                                                                                                             | Tag     |
| --- | ------------ | ---------------------- | -------------------------------------------------------- | ----------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| 1   | Dec 2, 15:30 | Claude (planning chat) | Draft `data/records.jsonl` from the synthetic data table | 8 structured records with `source_text` copied verbatim                 | Checked every field against the source table. Decided fields the table doesn't state are `null`, not `false` (e.g. `paid` on the college certificates), so the app can't imply facts the data doesn't support. | Refined |
| 2   | Dec 2, 15:47 | Claude (planning chat) | Build the core program for matcher, eligibility and plan | AI hardcoded Dani's program IDs into the matcher, eligibility and plan. | I had it move persona details into a profile file and update the spec first, so a second persona is new data, not new code. That matters for a statewide rollout with many user groups.                        | Refined |

## Moments worth telling in the video

<!-- Copy the strongest "Redirected" entries here with a sentence or two of detail: what didn't meet the bar, what you did instead, and why it matters for Dani or the state buyer. -->
