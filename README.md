# Lehigh Valley in 3D

Lehigh and Northampton counties, Pennsylvania, at true scale in your browser. Fly over 346,515 buildings, walk any street, see it at night, and build your own block. In English and [Spanish](https://valley.prismaiconsultants.com/es/).

**Open it: https://valley.prismaiconsultants.com**

It works on phones and computers. No account.

## Ways to help

| You | Do this |
|---|---|
| Know a neighborhood | [Report a fix](../../issues/new?template=fix.yml) |
| Have an idea for a block | Build it on the map, then [send it in](../../issues/new?template=block.yml) |
| Speak Spanish | Read [the Spanish map](https://valley.prismaiconsultants.com/es/) and [tell us what sounds wrong](../../issues/new?template=fix.yml) |
| Make 3D models | Model a landmark. See [CONTRIBUTING.md](CONTRIBUTING.md) |
| Write code | Read on |

## Run it

You need Node 22 or newer. `npm test` also needs Python 3.

    npm install
    npm start

Open http://localhost:4180. The map data isn't in this repository. It streams from the public site, so there is nothing else to download.

## Where things are

| Path | What |
|---|---|
| `src/main.js` | The map: loading, light, cameras, walking |
| `src/builder.js` | Build your block |
| `src/pieces.js`, `src/blockformat.js` | The pieces people can place, and the rules every block must pass |
| `src/names.js`, `src/walls.js` | Names on the map, and the walls that stop walkers |
| `src/es.js`, `tools/es_pages.mjs` | Spanish wording |
| `ai-page/`, `site/ai/` | [How the Valley uses AI](https://valley.prismaiconsultants.com/ai/): five projects, with prompts to copy for your town |
| `blocks/` | Blocks on the public map, one small file each |
| `landmarks/` | Modelled landmarks with their sources |
| `pipeline/` | How the map was made from public data |
| `tools/` | Build, preview and checks |
| `docs/` | Sources, accuracy and known limits |

## Add a piece

1. Add a line to `PIECES` in `src/blockformat.js`.
2. Draw it in `src/pieces.js` from boxes, cylinders and other simple shapes. One unit is one metre.
3. Start the map with `npm start`. In a second window, run `node tools/make_icons.mjs http://localhost:4180 your-id` to draw its picture.
4. Add its Spanish name to `src/es.js`.
5. Run `npm test`.

Starter ideas, like the pocket park, are lists of pieces in `IDEAS` in the same file.

## Coordinates

NAD83 UTM zone 18N (EPSG:26918), metres, with NAVD88 heights. In the scene, X is easting minus 460000, Y is height, and Z is 4496000 minus northing.

## License

Code: [MIT](LICENSE). Map data: [Open Database License](DATA-LICENSE.md). Please keep the credits.

An independent project started by Dr. Jeff Bullock and [PRISM AI Consultants](https://prismaiconsultants.com) in Allentown. It's not an official map of any city, county or organization, and it isn't for surveying, navigation or emergency use.
