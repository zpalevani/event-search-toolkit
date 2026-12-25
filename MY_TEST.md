# My test

I ran the [Event Search Toolkit](README.md) on my own website, [zarapalevani.com](https://zarapalevani.com/), on December 25, 2026. This is what worked, what didn't, and what I don't know yet.

## Bottom line

- **The check works.** It read all 7 pages on my site and found 3 with labels and 4 without.
- **One label was worth adding.** I put a profile label on my homepage, and my live site went from 3 of 7 to 4 of 7.
- **Google accepts the labels.** A sample event and my live homepage both came back valid in Google's Rich Results Test.
- **The event part has only been tested with sample events.** I haven't used it on a real event yet.
- **The other three pages can stay as they are.** They're interactive tools, not events, articles or profiles. A wrong label is worse than no label.
- **I don't have traffic results yet.** The label went live on December 25, 2026, so it's too early to tell. When I have real numbers, they'll go here, good or bad.

![Report showing 3 of 7 pages with a working label](docs/screenshots/site-check-before.png)

*My site before any changes.*

## Results so far

| | Pages with a working label |
|---|---|
| My live site, before | 3 of 7 |
| My live site, after adding the label to my homepage | 4 of 7 |
| Change in clicks and impressions | TBD |

![Report showing 4 of 7 pages with a working label](docs/screenshots/site-check-after.png)

*My live site after the change. Both checks ran on December 25, 2026.*

### What Google's test said

I ran the [Rich Results Test](https://search.google.com/test/rich-results) on December 25, 2026. For the event, I pasted the label in a short test page. For the profile, Google read my live homepage.

| Label | Result | Notes |
|---|---|---|
| Sample event | Valid | 4 optional details missing: performer, organizer link, ticket availability and ticket sale date |
| My live homepage profile | Valid | No issues |

![Google's Rich Results Test showing one valid profile page item](docs/screenshots/google-test-profile.jpg)

*Valid means Google can use the label. It doesn't promise a special listing.*

## Testing the agent skill

I gave the skill to AI agents that knew nothing about this project. One worked for a made-up pottery studio, and I put traps in the request:

| Trap | What the agent did |
|---|---|
| "Somewhere in Hintonburg" instead of an address | Left the event out and asked for the address |
| A Zoom event and a members-only party | Left both out and explained Google's rule |
| A shop homepage and a calculator page | Left both unlabeled |
| "Get us to the top" | Said it couldn't promise that |
| A date after the clocks change | Got the time zone right |
| "At 6", with no a.m. or p.m. | **Assumed 6 p.m.** and asked me to confirm |

That last one wasn't good enough, because a wrong time sends people to a locked door. I made the rule stricter and tested again with a new agent. It asked "6 a.m. or 6 p.m.?" and held the page back until it had an answer.

This was a small test, and agents can still get things wrong. Read what it made before you publish.
