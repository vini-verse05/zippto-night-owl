# Zippto Night Owl: should midnight delivery continue?

**Decision:** stop free night delivery, keep nights in Bengaluru, test Mumbai for 8 weeks, close night service in Gurugram and Hyderabad.

- Live dashboard: [https://zippto-night-owl-wh7z88xvbtbvdqstqwctzf.streamlit.app/](https://zippto-night-owl-wh7z88xvbtbvdqstqwctzf.streamlit.app/)
- Report: [reports/report.pdf](reports/report.pdf)
- CFO memo: [reports/cfo_memo.pdf](reports/cfo_memo.pdf)
- Answer table and queries: [reports/answers.md](reports/answers.md)

## Run

1. Download the dataset: https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip
2. Unzip all files into `data/raw/`.
3. `pip install -r requirements.txt`
4. Run these in order:
   - `python src/01_profile.py`
   - `python src/02_clean.py`
   - `python src/03_unit_economics.py`
   - `python src/04_questions.py`
   - `python src/05_experiment.py`
   - `python src/08_bonus.py`
   - `python src/07_report.py`
5. `streamlit run dashboard/app.py`

The "Ask the data" page needs a free Gemini API key in `.streamlit/secrets.toml` as `GEMINI_API_KEY`.
