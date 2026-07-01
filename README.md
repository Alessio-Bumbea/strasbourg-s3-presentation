# Strasbourg S3 Web Presentation

This folder contains a Reveal.js web version of `budapest_presentation_final.pptx`, adapted for a phone-friendly conference presentation with a QR code on the title slide.

## Files

- `index.html` - the Reveal.js presentation.
- `style.css` - the academic visual theme and responsive layout.
- `script.js` - Reveal initialization plus a simple offline fallback.
- `assets/images/` - images extracted from the original PowerPoint.
- `assets/gifs/` - place real animated GIFs here and reference them directly from `index.html`.
- `assets/videos/` - place MP4/WebM videos here if you use video instead of GIF.
- `assets/qr-code.png` - QR code shown on the title and contact slides.
- `scripts/update_url.py` - regenerates the QR code and updates the visible URL.

## Local Preview

From this folder:

```bash
python -m http.server 8000
```

Then open:

```text
http://localhost:8000/
```

The deck uses Reveal.js from a CDN. If the CDN is unavailable during local testing, the page still falls back to a basic keyboard-navigable deck.

## Publish on GitHub Pages

1. Create a GitHub repository, for example `strasbourg-s3-presentation`.
2. Upload the contents of this `presentation-web` folder.
3. In the GitHub repository, open `Settings -> Pages`.
4. Publish from the `main` branch and the repository root.
5. Wait for GitHub to provide the public URL, for example:

```text
https://username.github.io/strasbourg-s3-presentation/
```

## Update the QR Code

After the site is public, run:

```bash
python scripts/update_url.py "https://username.github.io/strasbourg-s3-presentation/"
```

This updates:

- `assets/qr-code.png`
- the QR link on the title slide
- the visible URL caption
- `assets/site-url.txt`

The built-in QR generator supports public URLs up to 106 UTF-8 bytes. If your final hosting URL is longer, use a shorter repository name, a custom domain, or a trusted short link.

## Add GIFs or Videos

GIFs should remain actual `.gif` files:

```html
<img src="assets/gifs/my-animation.gif" alt="Animated result matrix">
```

For large animations, MP4 is usually lighter on phones:

```html
<video controls autoplay loop muted playsinline>
  <source src="assets/videos/my-animation.mp4" type="video/mp4">
</video>
```

## PDF Backup

Open the hosted or local deck in a browser and add `?print-pdf` to the URL:

```text
http://localhost:8000/?print-pdf
```

Then use the browser print dialog and save as PDF. Put the result in `optional/presentation-backup.pdf` if you want to keep it with the web deck.
