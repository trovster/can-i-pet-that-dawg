![Can I Pet That Dawg? Make the dog wag its tail.](public/assets/img/og-image.jpg)

# Can I Pet That Dawg?

> **Make the dog wag its tail.**

[![Play Can I Pet That Dawg?](play-the-game.svg)](https://dawg.games.trovster.com)

Choose your dog and stroke it until its tail wags. Every dog has one spot it loves, and a pace it likes. There is no score, no timer and no way to lose: watch the ears, eyes and tail to see how it's going.

Built with three.js. Run `npm ci` and `npm run dev` with Node 24 (`.nvmrc`). `npm test` checks the rules and every dog file. `npm run build` runs TypeScript and produces `dist/`.

**Controls.** Drag a finger, or press and drag the mouse. On a keyboard, choose with Tab and Enter, and stroke with the arrow keys. Escape goes back to the dogs, and M mutes.

**What dogs like.**

- Somewhere nice. Most places are, but the spot is twice as good: look for hearts and a thumping back leg.
- The right pace. Some like it slow and soft, others firm and quick.
- Being stroked with the fur, from head to tail. Ears, chin, chest and belly can be scratched any way you like.
- Not having their paws or tail touched. You can't wag it for them.

**The dogs.** Husky, Cockapoo and Labrador, with a Dachshund, a Corgi and a Greyhound on the way. Each one's spot is always the same, so you can get to know them.

Dev shortcuts: `?dog=husky`, `?mood=90`, `?zones` (shows the places you can stroke) and, on the dev server, `?orbit` (turns the camera freely). `window.game` is available in development.

## GitHub Pages

The workflow in `.github/workflows/pages.yml` tests and builds the game, then deploys it to GitHub Pages on every push to `main`. `VITE_SITE_URL` sets the absolute social-sharing URLs, and defaults to `https://dawg.games.trovster.com/`. A service worker precaches the whole game, so it plays offline after its first load. Only the sound setting is saved, as `dawg:muted`.

## Assets

- `public/assets/models/`: one GLB for each dog. `docs/dogs.md` is their specification, and `scripts/dogs/` builds them with Blender.
- `public/assets/img/` and `public/assets/ui/`: portraits, social card, logo and icons, saved by `npm run artwork`.
- `public/assets/startup/`: iOS launch images, not committed. CI runs `scripts/startup-images.py` before the build.
- Sounds are synthesised in `src/Sound.ts`. There are no audio files.

How it was all made is in `docs/artwork.md`.
