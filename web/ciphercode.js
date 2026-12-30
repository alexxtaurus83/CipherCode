// CipherCode, SIL Open Font License 1.1.
const COVERED = /[A-Za-z0-9+\-/<>[\\\]^_|А-Яа-яЁё]/;

/** Makes the first `count` characters readable and leaves the rest as cipher signs. */
function decode(text, count = Infinity) {
  return [...text]
    .map((c, i) => (i < count && COVERED.test(c) ? String.fromCodePoint(c.codePointAt(0) + 0xe000) : c))
    .join("");
}
