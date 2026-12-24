# Lehigh Valley in 3D

Lehigh and Northampton counties, Pennsylvania, at true scale in your browser. Fly over 346,515 buildings, walk Hamilton Street in Allentown, and build your own block.

**Open it: https://valley.prismaiconsultants.com**

It works on phones and computers. No account.

## Ways to help

| You | Do this |
|---|---|
| Know a neighborhood | [Report a fix](../../issues/new?template=fix.yml) |
| Have an idea for a block | Build it on the map, then [send it in](../../issues/new?template=block.yml) |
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
| `blocks/` | Blocks on the public map, one small file each |
| `landmarks/` | Modelled landmarks with their sources |
| `pipeline/` | How the map was made from public data |
| `tools/` | Build, preview and checks |
| `docs/` | Sources, accuracy and known limits |

## Add a piece

1. Add a line to `PIECES` in `src/blockformat.js`.
2. Draw it in `src/pieces.js` from boxes, cylinders and other simple shapes. One unit is one metre.
3. Add a 192 pixel picture at `site/pieces/your-id.webp`.
4. Run `npm test`.

## Coordinates

NAD83 UTM zone 18N (EPSG:26918), metres, with NAVD88 heights. In the scene, X is easting minus 460000, Y is height, and Z is 4496000 minus northing.

## License

Code: [MIT](LICENSE). Map data: [Open Database License](DATA-LICENSE.md). Please keep the credits.

An independent project started by Dr. Jeff Bullock and [PRISM AI Consultants](https://prismaiconsultants.com) in Allentown. It's not an official map of any city, county or organization, and it isn't for surveying, navigation or emergency use.
