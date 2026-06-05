# Feedback

## Table of contents

- [Use Grade levels instead of Reading Ease](#use-grade-levels-instead-of-reading-ease)
- [“Analyze” seems like it’s not really very helpful, other than as a demonstration](#analyze-seems-like-its-not-really-very-helpful-other-than-as-a-demonstration)
- [Exclude certain sections from review?](#exclude-certain-sections-from-review)
- [Exclude certain terms from review?](#exclude-certain-terms-from-review)
- [FK Score can be hit and miss with formatting](#fk-score-can-be-hit-and-miss-with-formatting)
- [OpenAI response formatting messes up sometimes](#openai-response-formatting-messes-up-sometimes)
- [Show before/after FK scores](#show-beforeafter-fk-scores)
- [Give feedback on how sections relate to each other](#give-feedback-on-how-sections-relate-to-each-other)

In general, the feedback I got on the NOFO Scanner was very positive. There were also lots of helpful suggestions.

Mostly I didn’t implement them because I didn’t know enough about them. Some I didn’t implement because they would be a bunch of extra work, and it’s just a prototype.

In no particular order, here are other features that our NOFO writers mentioned would help improve the NOFO Scanner.

## Use Grade levels instead of Reading Ease

> _Many writers know the Word-embedded Flesch-Kincaid tool, where numbers are grade levels (lower is easier: 4–6 is “good”)._

Using grade levels is apparently much more familiar to writers, and makes more intuitive sense to a layperson. The reason I went with the “reading ease score” is because it seemed more precise to me. A score between 30 to 50 is the same grade level (“College”), and I figured it makes a difference whether a section scores as 30 (bad) vs 49 (not as bad).

But I heard it from many writers and probably it makes sense to forefront the grade level score, or change the design so you can flip between them or something (like on weather apps that have Celicus and Fahrenheit)

## “Analyze” seems like it’s not really very helpful, other than as a demonstration

> _Overall, I felt like the analysis option on its own was less helpful than the suggestions, and I wonder about combining them._

The 2 suggested prompts are “analyze this content” and “suggest plain language alternatives”. The feedback I received is that “suggest alternatives” is much more useful than “analyze”. Maybe it's worth completely removing “analyze”.

## Exclude certain sections from review?

and

## Exclude certain terms from review?

> _I found myself wishing that I could exclude some sections from the "scan" or else easily hide them. Like Contacts is one of the "hardest" sections, but there's actually nothing a writer can do about the reading level there._

> _I noticed it trying to correct sucky terms like “ambulatory care” which are unavoidable._

This one is also fairly obvious. Some sections of the NOFO use required language that writers are not allowed to modify. If the NOFO Scanner says they are scoring poorly, well, they can’t do anything about that. So the Scanner should ignore sections they are not able to modify, and only show ones they can modify.

This is not a particularly difficult change to make, but it needs a subject matter expert to define these sections, as offhand I don’t really know which sections to exclude.

Additionally, you could also let writers exclude sections ad-hoc so that you don’t need to have a perfect understanding of which NOFO sections to remove.

Similarly, some terms are either required language or just the kinds of words that score badly on an FK score (like a NOFO number or an email address). The FK score should have a per-NOFO option for terms to specifically ignore for this document.

Both of these changes increase the Scanner’s ability to find relevant content by removing false positives. If it is always highlighting language that users can’t edit, then it is not really succeeding in targeting where changes would be helpful.

## FK Score can be hit and miss with formatting

> _I saw names and titles get flagged as post-graduate level._

The FK score punishes long sentences with lots of syllables. This means that if your section contains a 100-cell table with one word in every cell, and no punctuation, the raw text of this will look to the FK analysis like a 100-word sentence and you will get an abysmal score.

Names, emails, phone numbers, etc also have this problem, where they are not common words so can be punished by an FK algorithm.

The previous point was about having whitelists for specific terms. This point is more about flagging that you need to do some pre-processing on what you pass to the FK scorer because can really punish some sections that are actually fine.

## OpenAI response formatting messes up sometimes

The returned format for suggested edits is right 90% of the time but sometimes formatting errors are visible. (Like empty lists, or messed-up tables). This is a bit tricky to solve because the formatting of the responses is also in the user-accessible prompt which I wanted to keep pretty short. Usually what works best with LLMs is giving them an example of the format you expect, but you would probably want to pull that into the system prompt and not the user-accessible part of the prompt.

## Show before/after FK scores

> _Could this feature also display a before-and-after reading ease score when language changes are made?_

This is a good idea but it would change how we handle responses. Current responses come back as raw Markdown or HTML, which we then render onscreen. However, to be able to run another FK scan over them, we should probably define a JSON format for the returned response, which we could easily process on the server to add FK scores to them before we show the users. As in, we need clean data we can parse to do reliable FK scores. This would also help with the "inconsistent formatting" point above because we are really asking the LLM to do 2 things for us: (1) give us content, and (2) do the formatting for that content. The important part is (1), we can do (2) ourselves.

## Give feedback on how sections relate to each other

NOFOs may refer to the same things in multiple places (eg, evaluation criteria). If you mention 5 evaluation criteria in one part of the NOFO and then in another part you explain 6 evaluation criteria, your NOFO sections are not consistent with each other.

Part of the success of the NOFO Scanner concept is that it deals with small parts of the NOFO so that you can make targeted interventions. This “relationships between sections” idea is a deliberate gap in the current Scanner’s capabilities, but would need to be carefully implemented so that it doesn’t overwhelm the LLM by just throwing the whole NOFO at it.

I think that seasoned NOFO writers probably know which sections should be compared to each other for consistency, but as a developer I don’t know that.
