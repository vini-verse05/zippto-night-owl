"""Ask a question in English; Gemini writes SQL, DuckDB runs it."""
from pathlib import Path
import duckdb
import streamlit as st
from google import genai
from google.genai import types

DATA = Path(__file__).resolve().parents[2] / "data" / "processed"
st.title("Ask the data")

@st.cache_resource
def database():
    con = duckdb.connect()
    for name, file in [("orders", "order_economics"), ("store_nights", "store_nights")]:
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM "
                    f"read_parquet('{(DATA / (file + '.parquet')).as_posix()}')")
    con.execute("SET enable_external_access = false")  # no file or network access
    con.execute("SET lock_configuration = true")
    schema = {t: con.execute(f"DESCRIBE {t}").df()[["column_name", "column_type"]]
              .to_dict("records") for t in ["orders", "store_nights"]}
    return con, schema

con, schema = database()
@st.cache_resource
def gemini():
    """Client plus the Flash text models this key can actually see."""
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"],
                          http_options=types.HttpOptions(api_version="v1beta"))
    skip = ("image", "tts", "audio", "live", "embedding")
    models = [m.name.removeprefix("models/") for m in client.models.list()
              if "generateContent" in (m.supported_actions or [])
              and "flash" in m.name and not any(w in m.name for w in skip)]
    return client, sorted(models, reverse=True)

try:
    client, models = gemini()
except Exception as e:
    st.error(f"Could not connect to Gemini: {e}")
    st.stop()
if not models:
    st.error("This API key has no Flash text model. Create a new key in AI Studio.")
    st.stop()
model = st.selectbox("Model (try another if one fails)", models)
question = st.text_input("Question", placeholder="Night orders by city since launch?")

if st.button("Ask") and question:
    system = f"""Write one DuckDB SELECT query that answers the question. Return only SQL.
Tables and columns: {schema}
Rules: orders holds delivered orders only. Night = is_night. Since launch = since_launch.
experiment_group is 'control' or 'free_delivery'. AOV = avg(gmv).
Margin before store cost = net_revenue - rider_cost - packaging_cost.
Night contribution margin = that sum for night orders since launch, minus
sum(store_cost) from store_nights (never join the two tables row by row)."""
    try:
        reply = client.models.generate_content(
            model=model, contents=question,
            config=types.GenerateContentConfig(system_instruction=system))
        sql = reply.text or ""
        sql = sql.replace("```sql", "").replace("```", "").strip()
        st.code(sql, language="sql")
        statements = duckdb.extract_statements(sql)
        if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
            st.error("Only a single SELECT query is allowed.")
        else:
            st.dataframe(con.cursor().execute(sql).df().head(500), hide_index=True)
            st.caption("AI-written query: check the SQL before relying on the result.")
    except Exception as e:
        st.error(f"Could not answer: {e}")