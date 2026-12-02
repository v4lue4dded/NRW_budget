# Vendored libraries

- `crossfilter2-1.5.4.min.js`: crossfilter2 1.5.4 (https://crossfilter.github.io/crossfilter/), Apache-2.0, see
  `crossfilter2-LICENSE`. Fetched from `https://unpkg.com/crossfilter2@1.5.4/crossfilter.min.js`; the copy on
  cdnjs has the same SHA-256 `75c2a54630562036d1a091dd575bb852d22c21798179757dd44d13be03a52e56`.
  `scripts/build_pages.py` inlines it into templates that contain `/*__CROSSFILTER__*/` (v04).
