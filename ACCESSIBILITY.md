# Accessibility

The Govbot social media trackers post new legislation in plain English on Bluesky, X, Threads and Instagram, so people can follow the laws that matter to them wherever they already read. That includes people who use a screen reader, zoom, voice control or a braille display.

## Our goal

Every post should make sense to someone who can't see its picture. Our [dashboard page](https://frankies2727.github.io/CHN-SocialMedia-Govbot-Main/) aims to meet [WCAG 2.2](https://www.w3.org/TR/WCAG22/) Level AA. That is a target, not a claim: no formal accessibility audit has been done.

## What the posts do today

- **Text first:** on Bluesky, X and Threads every post is text, a plain-English summary of the bill, with a link to its official page.
- **Instagram images carry alt text:** each bill card is described for screen readers as "<topic> bill <number> in <state>: <summary>".
- **Plain language:** summaries are written in plain English, avoiding legislative shorthand where possible.
- **Readable hashtags:** multi-word hashtags keep a capital letter at the start of each word (#NewYork, #ReproductiveRights), so screen readers say them as words.

## Supported platforms

We publish through each platform's own tools, so how a post reads also depends on the platform's own accessibility. We don't test the posts with screen readers on each platform regularly; reports are especially welcome.

## Known limitations

- **The weekly Instagram digest's slides have no alt text yet.** Every bill on them is also listed as text in the digest's caption.
- **If Instagram rejects a card's alt text, the post goes out without it,** so the bill still gets posted. The caption carries the same summary.
- **Summaries are written by an AI model** and can miss detail. Every post links the bill's official page.
- **Linked official pages aren't ours.** Legislatures' bill pages and PDFs belong to them, and some aren't accessible.

## Report a barrier

If a post or the dashboard gets in your way, please tell us. You don't need to tell us anything about yourself or your disability, and you don't need to send a screenshot.

- **Email:** [chn.govbot@gmail.com](mailto:chn.govbot@gmail.com)
- **GitHub:** open an issue with the [Accessibility barrier](https://github.com/frankies2727/CHN-SocialMedia-Govbot-Main/issues/new?template=accessibility.md) template.

It helps to say which account or post, and what got in the way.

## How we respond

- We aim to reply within a week.
- Each report becomes an issue labelled `accessibility`, so the work can be followed in public. Anything identifying you stays out of it.
- Problems that keep a post from being understood at all come first: missing alt text, or a summary that only makes sense with the picture.
- We tell you when it's fixed, or why it can't be fixed yet and what to do meanwhile.

## For contributors, people and coding agents alike

Before calling a change done, check that:

- every image a post carries gets alt text that says what the picture says;
- nothing in a post makes sense only with its picture, its colour or an emoji;
- hashtags keep a capital at the start of each word;
- changes to the dashboard work with the keyboard alone, keep text at 4.5:1 contrast or better, and respect reduced motion.

## Who keeps this current

The Govbot social media trackers' maintainers. We review this statement when we add a platform or a kind of post, and at least once a year.

Last reviewed: November 29, 2026.

Suggestions for this statement are welcome at the same email address.
