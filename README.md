# LeaseLens

Student housing contract analysis for England. Prototype; not legal advice.

## Deploy
Upload these files (at repository root) to a GitHub repository. In Render create a Web Service from that repository, using Python, build command `pip install -r requirements.txt`, start command `python app.py`. Set `OPENAI_API_KEY` in Environment, never in the repository. Optional `OPENAI_MODEL` defaults to gpt-4.1-mini. Render supplies PORT. Alternatively use the included render.yaml Blueprint. Open the generated service URL and test both sample and live analysis before submitting. Hosting plan availability may vary.

## Local
Install Python dependencies with `python -m pip install -r requirements.txt`; set OPENAI_API_KEY in your environment; run `python app.py`; open http://localhost:8000.

## Limits
Text-based PDFs only; sample mode is prewritten and needs no key. Live analysis sends extracted text to the AI provider. No application-level document persistence. A process-local global cap of 20 analysis attempts per hour is included; not a durable abuse protection system. Set provider project limits and monitor usage. Live model accuracy and deployment need verification. No legal certification.

## V8: accuracy-first analysis
Replace `app.py`, `index.html` and `importer.py` in the existing repository together. Existing environment variables and dependencies remain compatible. The engine uses four parallel batches, each reading the complete indexed document, followed by a separate AI review of the same source and a local source-reference/relevance check. Only reviewed findings are streamed. Fourteen topics are covered. Optional `OPENAI_REVIEW_MODEL` selects the review model; by default it uses the same model as extraction. This version makes eight API calls per agreement, so speed and costs may be higher than V7.1. A second AI review can still make errors; it is not independent human or legal validation.

Missing terms, unavailable personalised schedules and findings rejected by automated checks must be investigated separately. Page-less URL imports can omit linked documents and dynamic content; websites can deny automated access. Upload the complete downloaded PDF if importing fails. Text-only extraction cannot guarantee all text is captured from complex layouts, images, scanned pages or tables. Limits: 10 MB, 100 pages, 160,000 extracted characters; no OCR. This version targets English-language accommodation agreements, primarily England. Never rely on this tool as the sole basis for signing.

## Local regression tests
`python -m unittest -v test_regression.py` runs offline checks on selected financial patterns, evidence filtering, synthetic PDF/HTML parsing and mocked two-pass orchestration. They do not test live model output, actual university website access, deployment, or latency. Before replacing a working live demo, test Lancaster, Durham and a private provider with the existing key.
