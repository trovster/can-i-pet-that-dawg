# Artwork

**Can I Pet That Dawg?** uses the tagline **Make the dog wag its tail.** The paper colour is `#f6dfbf`, the ink `#3a2a24` and the logo orange `#e4572e`. Each dog has its own background colour, in `src/dogs.ts`.

## The dogs

The dogs were made by GPT-6.3 (Codex, `gpt-6.3-astra`, high effort). It wrote the Blender scripts in `scripts/dogs/`, compared renders of the result with the reference pictures, and improved them in rounds. Style: a hand-painted, carved figurine with realistic proportions, and fur made of crisp, overlapping locks. `docs/dogs.md` is the specification every file must meet.

To rebuild one (Blender 5.3):

```sh
blender -b --factory-startup --python-exit-code 1 -P scripts/dogs/husky.py
node scripts/dogs/compress.mjs husky
npm test
```

The script writes the full-size file and its contact sheet to `concepts/husky/` (not committed). `compress.mjs` writes the shipped file to `public/assets/models/`. Then run `npm run artwork` to update the pictures.

To add a dog: write `scripts/dogs/<dog>.py` using `common.py`, add a row to `src/dogs.ts`, and give it a spot no other dog has.

## Everything else

- **Logo:** `scripts/logo.py` (needs `fonttools`) sets the lettering in [Lilita One](https://fonts.google.com/specimen/Lilita+One) (SIL Open Font License) as outlines, adds the ears, the tail and the paw print, and writes `brand/logo.svg`.
- **Portraits, icons, social card and `logo.webp`:** `npm run artwork` opens `scripts/artwork.html` in Google Chrome and saves its pictures. They are rendered from the game's own dogs, camera and light.
- **Launch images:** `scripts/startup-images.py` (needs Pillow) draws the logo on the paper colour, matching the loading screen in `index.html`. It also prints the `<link>` tags for `index.html`.
- **Text:** [Baloo 2](https://fonts.google.com/specimen/Baloo+2) (SIL Open Font License), bundled through Fontsource.
