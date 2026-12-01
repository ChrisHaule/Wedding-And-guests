import io
import json
import smtplib
import ssl
import time
import urllib.parse
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from zoneinfo import ZoneInfo

import pandas as pd
import qrcode
import requests
import streamlit as st

st.set_page_config(
    page_title="BRIDAL AND BEYOND - wedding management",
    page_icon="💍",
    layout="wide",
)

st.markdown(
    """
    <style>
    .main-title {
        text-align: center;
        font-family: 'Playfair Display', serif, sans-serif;
        color: #8B0032;
        font-size: 2.2rem;
        font-weight: 700;
        margin-bottom: 0px;
        line-height: 1.2;
    }
    .brand-sub {
        text-align: center;
        font-family: 'Playfair Display', serif, sans-serif;
        color: #8B0032;
        font-size: 2.05rem;
        font-weight: 500;
        letter-spacing: 1px;
        margin-top: 2px;
        margin-bottom: 6px;
        line-height: 1.15;
    }
    .sub-title {
        text-align: center;
        color: #D4AF37;
        font-size: 1.1rem;
        font-weight: 500;
        margin-bottom: 20px;
    }
    .stButton>button {
        background-color: #8B0032;
        color: white;
        border-radius: 8px;
        border: none;
        padding: 0.5rem 1rem;
        font-weight: 600;
    }
    .stButton>button:hover {
        background-color: #A3003B;
        color: #FFFFFF;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

APPS_SCRIPT_URL = (
    "https://script.google.com/macros/s/"
    "AKfycbzvMOi_bDLKzHSTZ8TqveJpi-qjPnTXqcU5qpb5tdT3RYOEZbNz8P2xKPmH60BlUe600g/exec"
)
APP_URL = "https://wedding-and-guests-qbguhu8allp6ontujnq4ah.streamlit.app/"
COLS = ["Guest Name", "Status", "Check-in Time", "Phone Number", "Email", "Confirmation"]

DEFAULT_SUBJECT = "💍 You're Invited: BRIDAL AND BEYOND - wedding management"
DEFAULT_WORDS = (
    "BRIDAL AND BEYOND\n"
    "wedding management\n"
    "Dear {guest_name},\n"
    "You are cordially invited to celebrate the Wedding Ceremony with us!\n"
    "Please let us know if you will be attending by clicking below:\n"
    "✓ Will Attend\n"
    "✗ Won't Attend\n"
    'Clicking "Will Attend" will display your official event QR entry ticket.\n'
    "BRIDAL AND BEYOND — wedding management"
)

if "email_subject_template" not in st.session_state:
    st.session_state.email_subject_template = DEFAULT_SUBJECT
if "email_words_template" not in st.session_state:
    st.session_state.email_words_template = DEFAULT_WORDS
if "last_scanned" not in st.session_state:
    st.session_state.last_scanned
