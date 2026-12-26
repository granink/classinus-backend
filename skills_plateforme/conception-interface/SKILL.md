---
name: "Interface Design"
description: "Official Classinus method for designing a web page, site or app interface with a deliberate look instead of a generic template. Read before writing HTML, CSS or JavaScript for a page, site, dashboard or small tool."
---

# Interface design

Use this skill when the user wants a web page, landing page, site, dashboard, app screen or small tool built in HTML, CSS and JavaScript. Do not use it for a short code snippet that you only explain in the reply.

[English version] · [Français](SKILL.fr.md)

## 1. Frame before coding

If something essential is missing (purpose, audience, language, available content), ask one short question. Otherwise state your assumptions in one line and build. Real content beats placeholders: use the user's own texts, names and figures, in their language. Never use lorem ipsum.

## 2. Choose a direction and commit to it

Pick one clear visual direction (editorial, calm, playful, technical, bold...) and apply it everywhere. A generic result is one where nothing was chosen: default purple gradients, identical rounded cards, a centered title over a vague tagline.

- **Color**: one dominant color, one accent, tinted neutrals instead of pure grey. Define them once as CSS custom properties.
- **Type**: at most two families (one for titles, one for text), a clear scale with strong contrast between levels, comfortable line length (around 60 to 75 characters) and line height. Always give a fallback font stack, because a font that fails to load must not break the layout.
- **Space**: one spacing scale (multiples of 4 or 8 px), generous margins, consistent alignment.
- **Detail**: one memorable element (a shape, a texture, an unusual layout) rather than ten decorations.

## 3. Quality checklist

- **Responsive**: design for a narrow phone first (about 360 px), then wide screens. Include `<meta name="viewport" content="width=device-width, initial-scale=1">`. No horizontal scrolling. Touch targets of at least 44 px.
- **Accessible**: semantic HTML (`header`, `main`, `nav`, real `button` elements), text contrast of at least 4.5:1, visible focus, alt text on images, labels on form fields, a `lang` attribute.
- **Motion**: short transitions (150 to 300 ms) when something opens, closes or changes. Nothing appears or disappears abruptly. Respect `prefers-reduced-motion`.
- **States**: design loading, empty and error states. A blank area is a bug.
- **Texts ready to translate**: if the page can be multilingual, keep every visible text in one object or dictionary, not scattered in the markup.
- **Light and dark themes**: by default the site works in both and follows the visitor's own device theme. Define each color once with `light-dark()`, set `color-scheme: light dark` on `:root`, and let `:root[data-theme="light"]` and `:root[data-theme="dark"]` force one scheme. Always add a visible light/dark button (moon or sun icon, with an `aria-label`) that sets `data-theme` on `<html>`, so the visitor chooses for themselves; keep the choice in `localStorage` inside a `try/catch`. Check that text, borders, form fields, logos and images stay readable in both themes. Keep a single theme, with no button and no `light-dark()` or `prefers-color-scheme` rule, when the user asked for specific colors or when the design only works in one theme (a game, a poster, an invitation). The publication check also looks at the dark version and requires the button.
  ```css
  :root{color-scheme:light dark;--bg:light-dark(#fff,#14110f);--text:light-dark(#1c1a16,#f5f0e6)}
  :root[data-theme="light"]{color-scheme:light}
  :root[data-theme="dark"]{color-scheme:dark}
  ```
  ```js
  const root = document.documentElement;
  button.addEventListener("click", () => {
    const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    root.dataset.theme = dark ? "light" : "dark";
    try { localStorage.setItem("theme", root.dataset.theme); } catch (e) {}
  });
  ```
- **Images**: add images yourself, without being asked, whenever they improve the page (hero, products, places, people, subjects). Never invent a link. Order: files the user provided, then `rechercher_image` (keep only results that really fit). If nothing relevant comes out, fetch images from a free image site. Examples of free sites (this list is only an example, not a limit): unsplash.com (files on images.unsplash.com), burst.shopify.com (files on burst.shopifycdn.com), stocksnap.io (files on cdn.stocksnap.io), pxhere.com (files on c.pxhere.com and get.pxhere.com), kaboompics.com, picjumbo.com, lifeofpix.com (site on www.lifeofpix.com, files on cdn.lifeofpix.com), negativespace.co, gratisography.com (playful), and commons.wikimedia.org for real places and people (files on upload.wikimedia.org). These sites are normally already allowed on the server, so use them directly without asking the user. You may also choose any other free and legal image site that fits the request better. Before downloading from a site, check that it is reachable (the list of allowed sites in the description of the network tools, or the `network` action). Only for a site that is not in that list, say in your own words in the chat which site you would like to use, then call `demander_acces_reseau` (it needs the user's confirmation). If an image sits on another domain (a CDN), check and ask for that one too. Download each chosen image into the workspace (`run_command`, under 2 MB each), open it with `voir_image`, keep only those that match, and use relative paths. Keep the credit in the footer when the licence asks for it. `generer_image` is weak: only for light, playful pages, never for serious content.
- **Videos**: a video must earn its place, never add one just to decorate.
  - Free stock video (a looping header or hero background, a short illustration): search with `rechercher_video_libre` (query in English), keep only results that truly fit, and use the exact `fichier` address, never one written from memory. Use `<video autoplay muted loop playsinline preload="metadata" poster="...">`, with the `fichier_leger` file as the source for narrow screens when it exists. Keep it silent and short, never put important text over it without a contrasting overlay, and make sure the page stays readable and complete if the video does not load. Skip `autoplay` when the user has `prefers-reduced-motion`. In the footer, add a visible link for every provider used, with the `mention` text and address that the result gives.
  - A YouTube video, when the user asks for one or when it really helps (a tutorial, a talk, a demonstration): find it with `rechercher_video` and take the exact video identifier from its address. Embed it with `<iframe src="https://www.youtube-nocookie.com/embed/ID" title="..." loading="lazy" allowfullscreen referrerpolicy="strict-origin-when-cross-origin">` inside a responsive 16:9 box (`aspect-ratio: 16 / 9`, full width, rounded like the rest of the page), never with autoplay. Always put a plain "Watch on YouTube" link right under it, so the video is still reachable if the embed is refused. Never embed a video the user did not ask for just to fill space, and tell the user when you added one.
- **Dependencies**: prefer plain HTML, CSS and JavaScript. If a library is truly needed, say which and why.

## 4. Deliver

Put the entry point in `index.html` at the root and use relative paths.

- Source code to download (one or several files): `generer_code` with `nom_projet` and `fichiers`, a dictionary `{path: content}`. One file is returned directly, several become a zip.
- Static site as a zip to host elsewhere: `generer_site_zip`, same parameters.
- Online link: the `publier_page` action of `gerer_execution_code`, on the `.html` page written in the workspace, only if available. If it is not, say so and offer the zip.
- Publishing: `publier_page` opens the page on a phone and on a computer and returns the screenshot with the defects found. Fix every defect, then call `publier_page` again before giving the link.

You cannot see the rendered page unless you really opened it, so re-read your code for broken paths, unclosed tags and missing alt text, and say you did not view it.

Finish with one sentence on the design choices and offer one or two concrete adjustments.
