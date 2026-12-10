import streamlit as st

CSS = '''
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap');

html, body, [data-testid="stApp"] {
    font-family: 'DM Sans', system-ui, sans-serif;
}

.block-container {
    max-width: 1220px;
    padding-top: 2.1rem;
    padding-bottom: 3rem;
}

h1, h2, h3 {
    letter-spacing: -0.025em;
}

[data-testid="stMetric"] {
    background: color-mix(in srgb, currentColor 4%, transparent);
    border: 1px solid color-mix(in srgb, currentColor 15%, transparent);
    border-radius: 13px;
    padding: 13px 18px;
}

[data-testid="stMetricLabel"] {
    font-weight: 600;
}

[data-testid="stForm"], [data-testid="stExpander"] {
    border-radius: 13px;
}

.stButton > button {
    border-radius: 8px;
}

[data-testid="stDataFrame"] {
    border-radius: 10px;
}

.hero {
    padding: 1.35rem 1.6rem;
    background: linear-gradient(100deg,#112B43,#244B61);
    border-radius: 16px;
    margin-bottom: 1.5rem;
}

.hero h1 {
    color: #FFFFFF;
    margin: 0;
    font-size: 2rem;
}

.hero p {
    color: #D8E7EC;
    margin: .55rem 0 0 0;
    font-size: .99rem;
}

.pill {
    display: inline-block;
    padding: .25rem .65rem;
    border-radius: 20px;
    background: #134E4A;
    color: #CCFBF1;
    font-size: .84rem;
    font-weight: 700;
}
</style>
'''

def apply_style():
    st.markdown(CSS, unsafe_allow_html=True)

def hero(title, description):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{description}</p></div>', unsafe_allow_html=True)
