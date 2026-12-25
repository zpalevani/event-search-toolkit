# Event Search Toolkit

**Find out which pages on your website are missing the hidden tags Google reads, and what to fix first.**

By [Zara Palevani](https://zarapalevani.com/)

In a startup, the website often lands on the desk of someone in operations. This is for that person.

It checks your site against Google's published rules for **structured data**, the hidden tags that tell Google what a page is about. I call them **labels**. Then it:

- **sorts your pages into a to-do list**, with the most useful fixes first
- **tells you which pages to leave alone**, because not every page needs a label
- **warns you about site-wide problems**, like a broken sitemap
- **helps you create the missing labels** for events and profiles
- **compares your search numbers** before and after

Let an AI agent run it, or run it yourself. It's free, and it only needs Python.

**Start here:** [Let an AI agent do it](#let-an-ai-agent-do-it) · [Try it yourself](#try-it-yourself)

![Report grouping pages by what to do next](docs/screenshots/report-example.png)

*The report you get. This one is from [my own test](MY_TEST.md).*

---

## Is this for you?

**If you look after a website and can't tell whether Google understands it, this is for you.** It could be a startup's site, a small business, a portfolio or an event page.

It also fits if you:

- inherited a website and don't know what shape it's in
- host talks, workshops or meetups and want them to be eligible for Google's event listings
- keep your events in a spreadsheet and don't want to write code for each one
- want to see what's missing before you pay for an SEO tool

**It's not for you if** you run a large online store, your events are online only\*, or you want a promise of higher rankings. Nobody can honestly give you that last one.

\* **Why not online events?** It's Google's rule, not a limit of this toolkit. [Google's event guide](https://developers.google.com/search/docs/appearance/structured-data/event#content-guidelines) says: "Events must take place in a physical location." An in-person event that's also streamed can still qualify if you use the real venue's address. Your online event page can still show up as a normal search result, just not in the event listings. Please don't add a made-up address to get around this, because it gives Google false information.

---

## The challenge

A person can look at an event page and spot the date, the venue and the price. Google can often work these out too, but it has to interpret the page, and it can get things wrong.

**Structured data** spells it out. It's a small hidden label in the page's code that says "this is an event, it starts at 6 p.m., it's at this address." Visitors never see it. Google does.

The catch is that a missing or broken label is invisible too. Your page looks perfectly fine, so nothing tells you there's a problem. The same goes for a sitemap that lists the wrong pages, or a page that gives Google an old address.

## Does this really matter?

It depends on the page. I looked at what Google and people who test this for a living say, and it's more mixed than most advice suggests.

| Question | What I found |
|---|---|
| Will it raise my ranking? | **No.** Google's John Mueller has [said so directly](https://www.seroundtable.com/google-structured-data-ranking-39232.html) |
| Will it get me into AI answers? | **Don't count on it.** Google says it [isn't required](https://developers.google.com/search/docs/appearance/ai-features) for its AI features. Ahrefs followed [1,885 pages that added labels](https://ahrefs.com/blog/schema-ai-citations/) and saw no real gain, though all of them were already being mentioned in AI answers |
| Can it bring more visitors? | **Sometimes.** It depends on the type. In SearchPilot's tests, review labels brought [about 20% more search traffic](https://www.searchpilot.com/resources/case-studies/seo-split-test-lessons-adding-price-review-schema-product-pages) on one site, while article labels had [no clear effect](https://www.searchpilot.com/resources/case-studies/will-adding-article-schema-impact-organic-traffic) |
| So what is it good for? | **Making a page eligible for special results**, like [event listings](https://developers.google.com/search/docs/appearance/structured-data/event) |

**If you run in-person public events, start there.** That's the strongest reason to do this. Article and profile labels are cheap to add, but I wouldn't expect a jump in traffic from them.

*I checked these sources in December 2026.*

## The solution

| Step | Script | What it does |
|---|---|---|
| 1. Check | `check_site.py` | Finds missing and broken labels, suggests what each page is, and groups the work into a to-do list. Also checks your sitemap and main addresses |
| 2. Create | `make_labels.py` | Turns a spreadsheet of events, or a short profile, into labels |
| 3. Compare | `compare_search.py` | Puts two Search Console exports side by side |

## Scope

**Covered:** events, articles, and profiles of people or organizations. It checks up to 50 pages at a time, so on a bigger site you see a sample.

**Not covered:** products, recipes and the other label types Google supports, ticket sales, or a live connection to Search Console. The scripts check article labels but don't create them. The AI agent can write those for you. The scripts never change your website. You decide what gets published.

---

## Let an AI agent do it

Don't want to touch a terminal? The toolkit includes a **skill**: a plain-text file, [`SKILL.md`](SKILL.md), that teaches an AI agent how to run it. The agent does the work, and you approve what goes live.

**Install it in Claude Code** by pasting this into a terminal once:

```
git clone https://github.com/zpalevani/event-search-toolkit.git "$HOME/.claude/skills/event-search-toolkit"
```

Then start a new session in your website's folder and ask for the skill by name:

> Use the event-search-toolkit skill to check my site at https://your-site.com and tell me what Google can't understand. I also have a workshop on March 20, 2027, 1 to 4 p.m., at our studio.

**Why name it?** The skill can start by itself, but if you have other SEO skills installed, one of them might answer instead.

Using a different agent? Give it this folder and ask it to follow `SKILL.md`. It needs to be able to run Python.

Prefer to do it by hand? Follow [Try it yourself](#try-it-yourself).

| The agent does | You do |
|---|---|
| Checks your pages and explains the results | Answer its questions |
| Turns "March 20, 1 to 4 p.m." into the format Google reads | Approve the change before it goes live |
| Creates the labels and checks them | Run Google's test and request indexing |

**Read what it made before you publish.** Agents can get things wrong. I [tested this one with trick requests](MY_TEST.md#testing-the-agent-skill), and it made one mistake that I've since fixed. That was before I added the to-do list and the site-wide checks, so I haven't tested how it explains those yet.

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

You need your **sitemap**, a file that lists your pages. It's usually your address plus `/sitemap.xml`. If the tool says your sitemap only lists other sitemaps, open it in your browser and use one of the addresses inside.

```
python check_site.py https://your-site.com/sitemap.xml
```

Open `output/report.html` to see the results. It groups your pages by what to do, with the most useful first:

| Group | What it means |
|---|---|
| **Fix a broken label** | A label is there, but Google can't use it |
| **Page didn't load** | The page is missing, or the site refused the checker. Its label wasn't checked |
| **Add a label** | The page looks like an upcoming event, an article or news |
| **Consider a profile label** | It looks like an About page |
| **Staff and board bios** | It looks like a page about one team member. A label is allowed, but optional |
| **Check the event date** | It looks like an event, but the date isn't clear |
| **Look at by hand** | The page type isn't clear, and it may not need a label |
| **Leave alone** | A past event, a webinar or a list of pages |

It also warns you about problems that affect the whole site:

- **The sitemap is broken or incomplete.** It points to another site, or misses many pages your site links to.
- **The main address is wrong.** Each page can tell Google its main address, in a hidden line called a canonical tag. The report flags old `http://` addresses and ones that point to another site.
- **There are no event pages.** The events may be on a different site, so it lists the ones your home page links to.

If your sitemap lists none of your own pages, only your home page gets checked. Fix the sitemap, then run it again.

**The page types are guesses.** They come from the page's address and wording, in English only, so look at a page before you label it.

The check reads the two common label formats, JSON-LD and microdata. It can't see labels that are added after the page loads. If a result surprises you, test that page in the [Rich Results Test](https://search.google.com/test/rich-results).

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

## Keeping it working

Labels are easy to forget because you can't see them on the page. This is the routine.

### Right after you publish a label

1. Run `check_site.py` on your live site to confirm the label is really there.
2. Test the live address in the [Rich Results Test](https://search.google.com/test/rich-results).
3. Open [Search Console](https://search.google.com/search-console), paste the page's address into the top search bar and press Enter.
4. Click **Request indexing**. Once is enough. Asking again doesn't speed it up.
5. Write down the date, so you know where "before" ends and "after" starts.

**Easy to miss:** "URL is on Google" doesn't mean Google has seen your change. It may still have the older version. If your label type isn't listed under **Enhancements & Experience**, Google probably hasn't read the new version yet.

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

- Run the check again. Start with any warnings at the top, then **Fix a broken label**.
- Look in Search Console for new errors.
- Compare your search numbers, using two date ranges of the same length.

---

## Good to know

- **Online-only events don't count.\*** Google's event listings need a physical place ([why](#is-this-for-you)). Invite-only and members-only events don't qualify either.
- **Every event needs its own page.** One page listing all your talks won't work for event listings.
- **Labels don't guarantee anything.** They make a page eligible. Google still decides what to show.
- **A perfect score isn't the goal.** The right label on the right page is.
- **This isn't Google's verdict.** The check follows Google's published rules, but the [Rich Results Test](https://search.google.com/test/rich-results) has the final say.

## What's been tested

- **On my own site:** the checker and the profile label work, and Google's Rich Results Test accepted both the profile and a sample event. The details are in [My test](MY_TEST.md).
- **On larger company sites:** I only ran the checker. That's where the to-do list, the staff bio group and the sitemap warnings came from.
- **Not yet:** I haven't used it to publish a real event, and I don't have traffic results.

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
