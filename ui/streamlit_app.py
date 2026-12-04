from __future__ import annotations

import base64
import html
import os
import uuid

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")
API_KEY = os.getenv("API_KEY", "")
HEADERS = {"X-API-Key": API_KEY} if API_KEY else {}

st.set_page_config(page_title="Boot Search Agent", page_icon="🥾", layout="wide")

st.markdown("""
<style>
  .block-container {padding-top: 2rem; max-width: 1200px;}
  .boot-card {border: 1px solid rgba(128,128,128,.25); border-radius: 12px; padding: .75rem; height: 100%;}
  .boot-name {font-weight: 600; font-size: 1rem; margin: .4rem 0 .1rem 0;}
  .boot-meta {color: #8a8a8a; font-size: .85rem;}
  .badge {display:inline-block; padding: 1px 8px; margin: 2px 4px 2px 0; border-radius: 999px;
          font-size: .72rem; background: rgba(120,120,120,.15);}
  .src-bm25 {background: rgba(214,160,60,.25);}
  .src-semantic {background: rgba(60,120,214,.22);}
  .src-image {background: rgba(60,170,110,.25);}
  .src-text_to_image {background: rgba(150,90,200,.22);}
  .evidence {font-size: .8rem; color: #8a8a8a; font-style: italic; margin-top: .3rem;}
</style>
""", unsafe_allow_html=True)

st.title("🥾 Boot Search Agent")
st.caption("Search by description ")
