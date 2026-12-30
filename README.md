# CipherCode

![CipherCode](documentation/banner.png)

English | [Русский](README.ru.md)

CipherCode is a monospaced cipher font for Latin and Russian. Its signs aren't random: every sign is made from its letter, so locked text is real text, and you can decode it character by character.

I made it for the game [Merge Conflict](https://evialdev.itch.io/merge-conflict), where a human reviews code written by an AI. The human's code can be read, and the AI's code can't.

Ready files are on the [releases page](https://github.com/alexxtaurus83/CipherCode/releases).

## How it works

The core of the font is the [sixteen-segment display](https://en.wikipedia.org/wiki/Sixteen-segment_display), the kind that shows letters with glowing bars. Every cipher sign is built on its grid.

You can draw the grid yourself. Take a tall rectangle. Add a horizontal line through the middle, a vertical line through the middle, and both diagonals. That's eight lines, or sixteen bars if you cut each line in half. With all of them lit, this figure is the key.

A capital letter is drawn with parts of the key. The cipher sign is what remains of the key after you take the letter away:

- X is the two diagonals. Without them the key turns into a window with four panes.
- O is the frame. Without it the key turns into a star with eight rays.
- H is the left side, the right side and the middle line. Its sign looks a bit like an hourglass.

![The key minus a letter is its cipher sign](documentation/how-it-works.png)

This means you can read the signs without a table. Look at a sign, find the lines that are missing, and they form the letter. If you put a Starburst letter and its sign on top of each other, you get the full key again. (In Starburst Cyrillic the mark of Ё and Й and the tail of Ц and Щ are outside the key.)

It's only a puzzle. The key is the same for every letter, so don't hide real secrets with it.

## Where the idea comes from

The idea isn't mine. I saw this trick, a letter replaced with the lines it doesn't use, in a Soviet puzzle magazine in 1987.

The parts of it are older still, and many people have seen them:

- Signs with the sixteen-segment pattern existed as early as 1902.
- Soviet envelopes had a printed grid for the six digits of the postal code. You drew each digit along its nine lines, and a sorting machine could read it. Russia kept the grid.
- On an electronic clock, an eight has all seven lines lit. Every other digit is the same eight with some lines off.

People who make puzzles know the trick as well: the [CacheSleuth decoder](https://www.cachesleuth.com/segmentdisplay.html) has a mode called "Inverted (unlit segments)".

I looked for the history of this cipher and didn't find an author, a date or even a common name. If you know an older source, please open an issue.

What I made is the font: the strokes for each letter, the Russian alphabet and the script that draws them.

## Fonts

| Font | Readable letters | Characters |
|---|---|---|
| CipherCode Starburst | drawn with the same key, capitals only | Latin |
| CipherCode Starburst Cyrillic | drawn with the same key, capitals only | Latin and Russian |
| CipherCode Terminal | JetBrains Mono, capitals and lowercase | Latin |
| CipherCode Terminal Cyrillic | JetBrains Mono, capitals and lowercase | Latin and Russian |

The cipher signs are the same in all four fonts. Every character is 600 units wide, so text doesn't move when it's decoded.

| Folder | What's inside |
|---|---|
| `fonts/ttf`, `fonts/otf` | for desktop programs and game engines |
| `fonts/woff2`, `fonts/woff` | for websites, with `web/ciphercode.css` |
| `svg` | the key and each cipher sign as a picture |
| `sources/ufo` | the same outlines for font editors |

## Decode a letter

The font holds two pictures for each character. The normal code of the character shows the cipher sign. The readable character is 0xE000 further, in the Private Use Area of Unicode. This works for ASCII and Russian letters; dashes and curly quotes stay as they are:

```js
const readable = String.fromCodePoint(letter.codePointAt(0) + 0xE000);
```

```csharp
char readable = (char)(letter + 0xE000);
```

To decode a word letter by letter, add this number to one more character at each step. The font stays the same, and so does the width of the line.

Open `documentation/specimen.html` in a browser to try your own text.

For screen readers and search, keep the normal text in the page. A readable character from the Private Use Area means nothing outside this font.

## Characters

Cipher signs: A–Z, a–z, 0–9 and `+ - / < > [ \ ] ^ _ |`. The Cyrillic fonts add А–Я, а–я, Ё and ё.

- Lowercase letters use the signs of the capitals.
- All 47 Latin signs are different.
- Other punctuation is never encoded and looks the same in locked and decoded text: the rest of ASCII (`. , : ; ! ? ' " ( ) { }` and so on), dashes, the ellipsis, curly quotes and « ».

![Latin characters: Terminal, Starburst, cipher sign](documentation/characters-latin.png)

With Russian there are 80 characters and 62 different signs. Most of the pairs are fair: Russian А, В, Е, К, М, Н, О, Р, С, Т and Х look like the Latin letters, З matches the digit 3, Ч matches 4, and Б matches 6. The rest is a limit of the key. Й differs from И only by the mark on top, and Щ differs from Ш only by the small tail. Both are outside the key, so there's nothing to take away. In a word you guess the letter from its neighbors.

![Russian characters: Terminal, Starburst, cipher sign](documentation/characters-cyrillic.png)

![Punctuation: Terminal, Starburst](documentation/characters-punctuation.png)

## In the game

In Merge Conflict, words from programming fall behind the board. While there are no bugs on the board, you can read all of them. The more bugs the AI leaves, the more letters turn into signs, and when the human cleans the cells, the words open again. Names of locked projects and skills are written in cipher too, and they decode from left to right when they open.

For the game, the cipher is ordinary text. It can be translated, colored and wrapped like any other line.

## Build

I'm not a designer, and I didn't open a font editor. The font is a Python script. Every letter is a list of strokes in `sources/shapes.py`. This is the letter H:

```python
s["H"] = [L_FULL, R_FULL, H_FULL]
```

The script takes these strokes away from the key and writes both shapes into the font.

```
pip install -r requirements.txt
python sources/build.py
```

It writes the fonts, SVG and UFO files, the pictures and two zip packages in `dist`.

## License

[SIL Open Font License 1.1](OFL.txt). You can use the fonts in free and paid projects, change them and share them. You can't sell the fonts by themselves, and a changed version keeps the same license.

The readable letters of the Terminal fonts come from [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono), which has the same license.
