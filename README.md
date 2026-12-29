# Pipgrove 16

A pixel font for game menus, dialogue, and scoreboards. Its 378 characters include accented Latin letters, arrows, hearts, and stars. Equal-width digits keep timers and scores steady.

**[Try it in your browser](https://kevintngo.github.io/pipgrove/)** · **[Download the font](https://kevintngo.github.io/pipgrove/Pipgrove16.zip)**

![Pipgrove 16 alphabet, numbers, and symbols](docs/assets/specimen.png)

## Use it

- **Desktop** — Install the TTF or import it into your game engine.
- **Web** — Load the WOFF2 file with `@font-face`.
- **Bitmap** — Keep the FNT and PNG together and use nearest-neighbor filtering.

For crisp edges, use 16 px or whole multiples of 16 px.

## Build it

Edit [glyphs.txt](glyphs.txt). Each `X` fills one pixel. The last number in each header gives the bottom row’s position relative to the baseline.

```sh
python3 -m pip install -r requirements.txt
python3 build.py
```

The build writes the fonts, character map, and download ZIP to [docs](docs). To preview the site locally, run `python3 -m http.server --directory docs` and open [localhost:8000](http://localhost:8000).

## License

The font, source, and website are available under the [MIT License](LICENSE). Keep the license notice with redistributed copies.
