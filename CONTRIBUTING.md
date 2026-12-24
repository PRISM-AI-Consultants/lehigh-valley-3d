# Help build the valley

Start with one place you know. Small fixes count as much as big models.

## Send in a block

Build it on the map, press **Share my block**, then **Send on GitHub** or **Send by email**. A person checks it before it goes on the public map. We look for:

- Pieces that sit sensibly on the ground.
- A first name or nickname only. No addresses, phone numbers or private details.
- Kindness toward the people who live and work there. No ads, politics, or messages aimed at a person or business.
- Something that reads as an idea, not a claim that a project is approved.

By sending it, you agree it can be shared under the Open Database License. If you're under 13, ask a parent or teacher to send it for you.

**Reviewers:** open the link, look at it, then run `node tools/add_block.mjs "THE LINK"` and `npm test`.

## Report a fix

Give the place, what's wrong, how you know, and the date you saw it. Road, name and outline fixes are best made in [OpenStreetMap](https://www.openstreetmap.org), so every map gets them.

## Model a landmark

1. Copy `landmarks/manifest.template.json` to `landmarks/your-landmark/manifest.json`.
2. Export `model.glb` in metres, with its origin on the ground, +X east, +Y up and -Z north. Embed everything.
3. List the source, date and permission for the footprint, the shape and any textures. Say whether the height was measured, derived or estimated.
4. Check two corners against independent data and record how far off they are.
5. Run `python3 tools/check_landmark.py landmarks/your-landmark/manifest.json`.

Photograph only from public places. Leave out people, license plates and interiors. Don't trace Google, Apple or Bing imagery, and don't copy commercial models. If you don't know who owns something, leave it out and say so.

## Change the code

Open an issue first for anything large. Run `npm test` before you send a pull request, and check your change on a phone. Never add tracking, or anything that sends what people type to another service.

## Be good to each other

Be patient, assume good faith and keep criticism about the work. Harassment gets you removed. Report problems to info@prismaiconsultants.com.
