# CipherCode

![CipherCode](documentation/banner.png)

CipherCode is a monospaced cipher font. Its signs aren't random: every sign is made from its letter, so locked text is real text and can be decoded character by character.

I made it for the game [Merge Conflict](https://evialdev.itch.io/merge-conflict), where code written by an AI can't be read until it's reviewed.

## How it works

Take a rectangle, add both middle lines and both diagonals. This figure is the key. The sign of a letter is the key without the strokes of that letter.

![The key minus a letter is its cipher sign](documentation/how-it-works.png)

Put a Starburst letter and its sign on top of each other, and you get the full key again. (In Starburst Cyrillic the mark of Ё and Й and the tail of Ц and Щ are outside the key.)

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

The normal code of a character shows the cipher sign. The readable character is 0xE000 further, in the Private Use Area of Unicode. This works for ASCII and Russian letters; dashes and curly quotes stay as they are:

```js
const readable = String.fromCodePoint(letter.codePointAt(0) + 0xE000);
```

```csharp
char readable = (char)(letter + 0xE000);
```

Open `documentation/specimen.html` in a browser to try your own text.

For screen readers and search, keep the normal text in the page. A readable character from the Private Use Area means nothing outside this font.

## Characters

Cipher signs: A–Z, a–z, 0–9 and `+ - / < > [ \ ] ^ _ |`. The Cyrillic fonts add А–Я, а–я, Ё and ё.

- Lowercase letters use the signs of the capitals.
- All 47 Latin signs are different. With Russian there are 80 characters and 62 different signs: А looks like the Latin A, so it has the same sign.
- Other punctuation is never encoded and looks the same in locked and decoded text: the rest of ASCII (`. , : ; ! ? ' " ( ) { }` and so on), dashes, the ellipsis, curly quotes and « ».

![Latin characters: Terminal, Starburst, cipher sign](documentation/characters-latin.png)

![Russian characters: Terminal, Starburst, cipher sign](documentation/characters-cyrillic.png)

![Punctuation: Terminal, Starburst](documentation/characters-punctuation.png)

## Build

The fonts are made by a Python script. The strokes of each letter are in `sources/shapes.py`.

```
pip install -r requirements.txt
python sources/build.py
```

It writes the fonts, SVG and UFO files, the pictures and two zip packages in `dist`.

## License

[SIL Open Font License 1.1](OFL.txt). You can use the fonts in free and paid projects, change them and share them. You can't sell the fonts by themselves, and a changed version keeps the same license.

The readable letters of the Terminal fonts come from [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono), which has the same license.
