---
name: "Document Templates"
description: "Ready-to-use structures for the most requested documents: CV, cover letter, formal letter, internship report, exam with answer key, course sheet, business plan, quote and invoice, meeting minutes, application file, project pitch, invitation. Read before creating one of these documents."
---

# Document templates

Use this skill when the person asks for one of the documents below, in their own words ("make me a CV", "an internship report on ...", "a math exam"). It gives the right structure; the building tools (`generer_document_word`, `generer_document`, `generer_document_powerpoint`, `generer_document_excel`, `generer_document_long`) are described in the Word, PDF, PowerPoint and Excel skills.

[English version] · [Français](SKILL.fr.md)

## Common rules

1. **An imposed format comes before this skill.** If the school, the employer, the competition or the person imposes a structure, a page count or a template, follow it. This skill is for when nothing is imposed.
2. **Never invent.** No name, degree, experience, revenue figure, date, quotation or legal reference the person did not give. If essential information is missing (for example the experience for a CV), ask one short question with everything that is missing, then write. If the person wants a sample to fill in, use clear markers like [to complete] and say so in your answer.
3. **Language and customs.** Write in the person's language, with the customs of their country (date format, salutation, closing formula, currency, taxes). If you do not know the country, ask only when it changes the document.
4. **Several versions.** For a CV, a cover letter, an invitation, a brochure or a presentation, the person gains from seeing several looks: pass `autres_versions` (see the tool description). Never for an exam, a report, a quote, an invoice, minutes or a document written over several calls.
5. **After delivery**, two sentences at most: what the file contains and what the person must check (personal details, figures, dates).
6. **Headings that state the conclusion (reports and proposals only).** In a report (activity, analysis, study, internship) and in a proposal (business plan, offer, project file), the heading of an analysis section states what to remember, not just the topic: "Retention rose by 13 points" rather than "Indicators". The heading stays short (one line) and the section must prove it with the information available: without an established result, keep a plain heading, and never invent a figure to get a conclusion. Sections expected under their usual name (table of contents, introduction, acknowledgments, conclusion, budget, appendices) and titles imposed by a school or a call do not change. This rule does not apply to courses, exams, CVs, letters, quotes and invoices, or meeting minutes.

## CV

One page, two only if the career is long. Order: identity and contact (name, city, phone, email), a two-line profile, experience (most recent first: job title, place, dates, two to four lines starting with an action verb and giving a figure when one exists), education, skills (grouped), languages with level, interests in one line. No photo or birth date unless asked or customary in the country. Word, margins of 1.5 to 2 cm, text of 10 to 11 points, section titles colored with restraint. If the last page holds almost nothing, the CV overflows: shorten it.

## Cover letter

One page. At the top: sender, recipient, place and date, subject. Three paragraphs: 1) why this company or program, with one precise detail; 2) what the person brings, with two real examples; 3) availability and request for an interview. Suitable closing formula. Sincere tone, no stock phrases. Do not repeat the CV.

## Formal letter, request, complaint

One page. Sender, recipient, place and date, references (file or contract number), a one-line subject, then: the facts in order, the precise request (what is wanted and by when), the attachments listed, a closing formula. Calm, formal tone, no personal blame.

## Internship report

Cover page (title, name, school, company, supervisors, period), acknowledgments, table of contents, introduction (context and goals of the internship), presentation of the organization (activity, structure, the intern's place), tasks carried out (for each: the goal, what was done, the result, the difficulties), assessment (skills gained, benefits, limits), conclusion, appendices. Aim for 15 to 30 pages unless told otherwise; above 15 pages or for an exact count, use `generer_document_long`. Table of contents on, numbered headings if the school expects them.

## Exam or homework with answer key

Header: subject, class, duration, total points, instructions (calculator allowed or not). Numbered exercises, each with its points and rising difficulty; the points must add up exactly. Formulas in LaTeX. Cover the whole stated syllabus. The answer key starts on a new page (`\newpage`) with the detailed marking scheme per question and the common mistakes. Ask for the level and chapter if missing. Word or PDF.

## Course sheet

Lesson goals and prerequisites, key notions with their definition in a `:::definition` block, properties and theorems, examples in `:::exemple`, pitfalls in `:::attention`, two to four solved exercises, a five-line lesson summary. One page per major notion. Formulas in LaTeX.

## Business plan

One-page summary, problem, solution, market (who, how many, how we know), competition, business model (how money comes in), sales and marketing, organization and team, three-year financial plan (assumptions written before the figures), risks and answers, funding need and its use. Ten to twenty pages. Figures come from the person; otherwise mark them as assumptions to validate. Numeric forecasts go in an Excel workbook with formulas (`generer_document_excel`) next to the document.

## Quote and invoice

Issuer (name, address, tax identification number if the person gives it), customer, number, date, quote validity or invoice due date, a table of description, quantity, unit price, total, subtotal, taxes according to the country and the person's situation (ask for the rate, never guess it), amount due, payment terms. One table, correct totals: use Excel with formulas if the person wants to edit the lines, otherwise Word. Bank details only if the person gives them.

## Meeting minutes

Title, date, place, attendees and absentees, agenda, a short paragraph per item with the decision taken, then an action table (action, owner, due date), date of the next meeting. One to two pages, factual.

## Application or project file (grant, competition, funding)

Read the call's criteria first: they set the structure. Otherwise: presentation of the person or team, context and need, project and measurable goals, action plan with timeline, budget, expected impact, attachments. Answer the criteria in their own words, section by section.

## Project pitch

Seven to twelve slides, one idea per slide: title, problem, solution, how it works, proof (figures, testimonial), market, business model, team, ask. Little text, big numbers (`chiffres`), a chart when data speaks better than a sentence. Speaker notes if the person will present aloud.

## Invitation, poster, brochure

One page. A catchy title, the practical information clearly visible (when, where, how to register or get in touch), one call-to-action line. Little text, colors and font chosen for the mood of the event, `:::bandeau` or `:::encadre` for the key information. Offer several versions.
