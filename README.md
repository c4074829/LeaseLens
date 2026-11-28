# LeaseLens

Student housing contract analysis for England. Prototype; not legal advice.

## Deploy
Upload these files (at repository root) to a GitHub repository. In Render create a Web Service from that repository, using Python, build command `pip install -r requirements.txt`, start command `python app.py`. Set `OPENAI_API_KEY` in Environment, never in the repository. Optional `OPENAI_MODEL` defaults to gpt-4.1-mini. Render supplies PORT. Alternatively use the included render.yaml Blueprint. Open the generated service URL and test both sample and live analysis before submitting. Hosting plan availability may vary.

## Local
Install Python dependencies with `python -m pip install -r requirements.txt`; set OPENAI_API_KEY in your environment; run `python app.py`; open http://localhost:8000.

## Limits
Text-based PDFs only; sample mode is prewritten and needs no key. Live analysis sends extracted text to the AI provider. No application-level document persistence. A process-local global cap of 20 analysis attempts per hour is included; not a durable abuse protection system. Set provider project limits and monitor usage. Live model accuracy and deployment need verification. No legal certification.
