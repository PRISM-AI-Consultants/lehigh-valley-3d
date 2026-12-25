# How the Valley uses AI

The page at https://valley.prismaiconsultants.com/ai/. It shows five free AI projects from the Lehigh Valley: what AI did, what people did, and a prompt you can copy to start something smaller in your own town.

## Use the prompts

Open a file in `kits/`, paste it into any AI chat, and replace each [BRACKET] with your own facts.

| File | What it makes |
|---|---|
| `map.txt` | A simple map of places in your town |
| `game.txt` | A short game that teaches one job skill |
| `directory.txt` | A checklist for one business before you list it |
| `money.txt` | A clear table from one grant page |
| `training.txt` | Typed practice for a task, one step at a time |

Check what the AI gives you before you share it. Leave out passwords, health records and other private details.

## Make this page for your town

1. Change the stories at the top of `build.py` and the wording in `template.html`.
2. Put your own pictures in `site/ai/img/`. The map is one picture, and each pin's place is set in percent from the left and the top.
3. Run `python3 ai-page/build.py`. It needs only Python 3 and writes `site/ai/index.html`.

Please use your own name, logo and pictures. Get a clear yes before you publish anyone's name, face or business.
