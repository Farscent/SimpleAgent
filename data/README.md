# Restaurant knowledge base

No restaurant facts or PDF were bundled during development. The notebook references the following original course asset:

https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/7vgNfis17dQfjHAiIKkBOg/The-Daily-Dish-FAQ.pdf

The source could not be retrieved in this environment. Its contents and redistribution rights have **not** been verified. A public URL is not a redistribution license.

After obtaining the document from its authorized source and checking permitted use, place a local copy at `data/The-Daily-Dish-FAQ.pdf`, or set `RESTAURANT_PDF_PATH` to another authorized FAQ. PDFs are ignored by Git. For a public deployment, add a PDF only after confirming redistribution permission; for a private repository, check that the hosting provider's use is permitted too.

Supported format (this is a format example, not restaurant data):

```text
1. Q: Your question?
A: Its documented answer.

2. Q: Another question?
A: Its documented answer.
```

Numbering is optional; Q:/A: markers and extractable text are required. Maximum 10 MB / 100 pages. Scanned/image-only or password-protected PDFs are rejected. OCR is not implemented. Repeated headers, columns or unusual layouts may require a reviewed parser adjustment; test the actual document before use.

Restaurant-relative weather requires a location answer whose question contains `located`, `location` or `address` and whose answer has an explicit `City: ...` field or `Located in <city>.` clause. An address-only answer that cannot be interpreted safely results in a request for a named city. Do not fill in the city from guesswork.

`tests/synthetic_faq.json` exists only for labeled demonstrations and tests. The application never uses it as a substitute restaurant knowledge base.
