# Event Search Toolkit

**I wanted to know if Google understands my website. For 4 of my 7 pages, it was left to guess.**

By [Zara Palevani](https://zarapalevani.com/) · Personal search experiment · December 2026

Three small Python scripts that check your pages for search labels, create the missing ones, and compare your search numbers before and after. It's free, and there's nothing extra to install beyond Python.

![Report showing 3 of 7 pages with a working label](docs/screenshots/site-check-before.png)

*My own site on December 25, 2026, before any changes.*

---

## Is this for you?

**If you run a small website, portfolio or event page, and you publish good work but can't tell whether Google understands it, this is for you.**

It also fits if you:

- host talks, workshops or meetups and want them to be eligible for Google's event listings
- keep your events in a spreadsheet and don't want to write code for each one
- want to see what's missing before you pay for an SEO tool

**It's not for you if** you run a large online store, your events are online only\*, or you want a promise of higher rankings. Nobody can honestly give you that last one.

\* **Why not online events?** It's Google's rule, not a limit of this toolkit. [Google's event guide](https://developers.google.com/search/docs/appearance/structured-data/event#content-guidelines) says: "Events must take place in a physical location." An in-person event that's also streamed can still qualify if you use the real venue's address. Your online event page can still show up as a normal search result, just not in the event listings. Please don't add a made-up address to get around this, because it gives Google false information.

---

## Bottom line

- **The check works.** It read all 7 pages on my site and found 3 with labels and 4 without.
- **One label was worth adding.** I put a profile label on my homepage, and my live site went from 3 of 7 to 4 of 7.
- **Google accepts the labels.** A sample event and my live homepage both came back valid in Google's Rich Results Test.
- **The event part has only been tested with sample events.** I haven't used it on a real event yet.
- **The other three pages can stay as they are.** They're interactive tools, not events, articles or profiles. A wrong label is worse than no label.
- **I don't have traffic results yet.** The label went live on December 25, 2026, so it's too early to tell. When I have real numbers, they'll go here, good or bad.

---

## The challenge

A person can look at an event page and spot the date, the venue and the price. To a search engine, it's mostly a block of text.

**Structured data** fixes that. It's a small hidden label in the page's code that says "this is an event, it starts at 6 p.m., it's at this address." Visitors never see it. Google does.

The catch is that a missing or broken label is invisible too. Your page looks perfectly fine, so nothing tells you there's a problem.

## The solution

| Step | Script | What it does |
|---|---|---|
| 1. Check | `check_site.py` | Reads your pages and reports which have working labels |
| 2. Create | `make_labels.py` | Turns a spreadsheet of events, or a short profile, into labels |
| 3. Compare | `compare_search.py` | Puts two Search Console exports side by side |

## Scope

**Covered:** events, articles and personal profiles, on sites of up to 50 pages.

**Not covered:** products, recipes, ticket sales, or a live connection to Search Console. The scripts never change your website. You decide what gets published.

---

## Try it yourself

You need [Python](https://www.python.org/downloads/) 3.11 or newer. I ran this on Windows with Python 3.13.

### 1. Get the files

```
git clone https://github.com/zpalevani/event-search-toolkit.git
cd event-search-toolkit
```

No Git? Click the green **Code** button on GitHub, choose **Download ZIP**, unzip it, and open a terminal in that folder.

**New to the terminal?** It's a window where you type commands instead of clicking. You paste one line, press Enter, and read what comes back.

- **Windows:** open the toolkit folder in File Explorer, right-click an empty area and choose **Open in Terminal**.
- **Mac:** open the **Terminal** app, type `cd` and a space, drag the toolkit folder into the window, and press Enter. If `python` isn't found, use `python3`.

To check that Python is ready, run `python --version`. You should see 3.11 or higher.

### 2. Check your site

You need your **sitemap**, a file that lists your pages. It's usually your address plus `/sitemap.xml`.

```
python check_site.py https://your-site.com/sitemap.xml
```

Open `output/report.html` to see the results. **Fix** means something is broken. **No label** means Google has to work it out alone.

### 3. Create event labels

Start with my sample file, which has two good events and two I broke on purpose:

```
python make_labels.py events examples/events.csv --sample
```

```
Skipped line 4 (Sample: Event With No Address): Venue has no address
Skipped line 5 (Sample: Event That Ends Before It Starts): Event ends before it starts
Made 2 of 4 event pages in output\events
```

The two broken events never become pages, so the mistake is caught before Google sees it.

![A sample event page with date, venue and price](docs/screenshots/sample-event-page.png)

For your own events, copy `examples/events.csv`, replace the rows, and leave out `--sample`. That option adds the yellow banner and hides the page from Google, so fake events don't end up in search.

Write times like `2027-03-10T18:00-05:00`. The last part is the time zone, and it's easy to miss.

### 4. Create a profile label

Edit `examples/profile.json` with your own name and links. Set `type` to `Person` if the page is about you, or `Organization` if it's about a business. The script won't guess, because the wrong one gives Google wrong information. Then run:

```
python make_labels.py profile examples/profile.json
```

Paste the contents of `output/profile-label.html` inside the `<head>` of your About page. A homepage works too, if the page is mainly about you. For a shop, use the About page, because Google says a store's main homepage isn't a profile.

### 5. Test it with Google before you publish

My check covers the basics. Google has the final say, so paste your page's code into the [Rich Results Test](https://search.google.com/test/rich-results) first.

### 6. Measure what changed

[Search Console](https://search.google.com/search-console) is Google's free tool that shows how often your pages appear in search and get clicked.

1. **Before** you publish, open **Performance → Search results**, pick a date range, and choose **Export → CSV**.
2. Publish your labels.
3. Wait, then export again with a range of the same length.
4. Unzip both into a folder called `private`, then compare them:

```
python compare_search.py private/before/Pages.csv private/after/Pages.csv
```

To see how it looks first, use the made-up numbers I included:

```
python compare_search.py examples/sample-before.csv examples/sample-after.csv
```

**Keep your exports private.** They can include what real people typed into Google. The `private` folder is set up so Git ignores it.

---

## Let an AI agent do it

Don't want to touch a terminal? The toolkit includes a **skill**: a plain-text file, [`SKILL.md`](SKILL.md), that teaches an AI agent how to run it. The agent does the work, and you approve what goes live.

**Install it in Claude Code** by pasting this into a terminal once:

```
git clone https://github.com/zpalevani/event-search-toolkit.git "$HOME/.claude/skills/event-search-toolkit"
```

Then start a new session in your website's folder and ask for the skill by name:

> Use the event-search-toolkit skill to check my site at https://your-site.com and tell me what Google can't understand. I also have a workshop on March 20, 2027, 1 to 4 p.m., at our studio.

**Why name it?** The skill can start by itself, but when I asked my own setup to "check my site", a different SEO skill answered instead. Naming it avoids the mix-up.

Using a different agent? Give it this folder and ask it to follow `SKILL.md`. It needs to be able to run Python.

Prefer to do it by hand? Follow [Try it yourself](#try-it-yourself).

| The agent does | You do |
|---|---|
| Checks your pages and explains the results | Answer its questions |
| Turns "March 20, 1 to 4 p.m." into the format Google reads | Approve the change before it goes live |
| Creates the labels and checks them | Run Google's test and request indexing |

### How I tested it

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

---

## Keeping it working

Labels are easy to forget because you can't see them on the page. This is the routine.

### Right after you publish a label

1. Run `check_site.py` on your live site to confirm the label is really there.
2. Test the live address in the [Rich Results Test](https://search.google.com/test/rich-results).
3. Open [Search Console](https://search.google.com/search-console), paste the page's address into the top search bar and press Enter.
4. Click **Request indexing**. Once is enough. Asking again doesn't speed it up.
5. Write down the date, so you know where "before" ends and "after" starts.

**Easy to miss:** "URL is on Google" doesn't mean Google has seen your change. It may still have the older version. When I inspected my homepage right after adding the label, it was already indexed, but only **HTTPS** was listed under **Enhancements & Experience**.

### A few days later

Inspect the same address again and check two things:

- **Page indexing → Last crawl** shows a date after you published.
- Your label type, such as **Profile page** or **Events**, is listed under **Enhancements & Experience**.

If the last crawl is still older than your change, give it more time.

### When something changes

| What changed | What to do |
|---|---|
| You added a page | Add it to your sitemap, then run the check |
| You redesigned the site or changed a template | Run the check on every page, because labels can disappear without any visible sign |
| An event has a new venue | Update the spreadsheet, make the page again and republish it |
| An event has a new date or time | Do the same, then follow Google's [rescheduled example](https://developers.google.com/search/docs/appearance/structured-data/event#rescheduled) to add the old date by hand. The script doesn't do this yet |
| An event was canceled | Keep the page and change `EventScheduled` to `EventCancelled` in its label by hand. The script doesn't do this yet |
| Your name, links or bio changed | Update `profile.json` and replace the old label. Don't add a second one |

### Once a month

- Run the check again and fix anything marked **Fix**.
- Look in Search Console for new errors.
- Compare your search numbers, using two date ranges of the same length.

---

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

## What I learned

- **Online-only events don't count.\*** Google's event listings need a physical place ([why](#is-this-for-you)). Invite-only and members-only events don't qualify either.
- **Every event needs its own page.** One page listing all your talks won't work for event listings.
- **Labels don't guarantee anything.** They make a page eligible. Google still decides what to show.
- **7 of 7 isn't the goal.** The right label on the right page is.

## The honest trade-off

Labels help Google read your page. They don't make the page worth reading. And if your clicks go up afterwards, that alone doesn't prove the labels did it, because seasons, new posts and Google itself all change too. On a small site, a handful of visitors can swing the numbers.

---

## Tools and links

| Tool | What I use it for |
|---|---|
| [Python](https://www.python.org/) | Runs the three scripts |
| [Schema.org Event](https://schema.org/Event) | The shared vocabulary for labels |
| [Google's event guide](https://developers.google.com/search/docs/appearance/structured-data/event) | The rules behind the event check |
| [Google's article guide](https://developers.google.com/search/docs/appearance/structured-data/article) | The rules behind the article check |
| [Google's profile guide](https://developers.google.com/search/docs/appearance/structured-data/profile-page) | The rules behind the profile check |
| [Rich Results Test](https://search.google.com/test/rich-results) | Google's own check before publishing |
| [Search Console](https://search.google.com/search-console) | Clicks and impressions |

Changing the scripts? Run the tests first: `python -m unittest discover tests`

## More from me

[Website](https://zarapalevani.com/) · [LinkedIn](https://www.linkedin.com/in/zara-palevani/) · [X](https://x.com/zarapalevani) · [How I work](https://github.com/zpalevani/working-with-zara)
