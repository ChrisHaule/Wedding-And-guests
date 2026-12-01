import streamlit as st
import pandas as pd
import qrcode
import io
import requests
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from zoneinfo import ZoneInfo
import urllib.parse
import json
import time

# ---------------------------------------------------------
# Page Configuration & Styling
# ---------------------------------------------------------
st.set_page_config(
    page_title="BRIDAL AND BEYOND - wedding management",
    page_icon="💍",
    layout="wide"
)

st.markdown("""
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
        font-size: 1.35rem;
        font-weight: 500;
        letter-spacing: 1px;
        margin-top: 2px;
        margin-bottom: 6px;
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
""", unsafe_allow_html=True)

# Your exact verified Google Apps Script Web App URL
APPS_SCRIPT_URL = "https://script.google.com/macros/s/AKfycbzvMOi_bDLKzHSTZ8TqveJpi-qjPnTXqcU5qpb5tdT3RYOEZbNz8P2xKPmH60BlUe600g/exec"
REQUIRED_COLS = ["Guest Name", "Status", "Check-in Time", "Phone Number", "Email", "Confirmation"]

DEFAULT_EMAIL_SUBJECT = "💍 You're Invited: BRIDAL AND BEYOND - wedding management"

DEFAULT_EMAIL_WORDS = """BRIDAL AND BEYOND
wedding management
Dear {guest_name},
You are cordially invited to celebrate the Wedding Ceremony with us!
Please let us know if you will be attending by clicking below:
✓ Will Attend
✗ Won't Attend
Clicking "Will Attend" will display your official event QR entry ticket.
BRIDAL AND BEYOND — wedding management"""

if "email_subject_template" not in st.session_state:
    st.session_state.email_subject_template = DEFAULT_EMAIL_SUBJECT

if "email_words_template" not in st.session_state:
    st.session_state.email_words_template = DEFAULT_EMAIL_WORDS

# ---------------------------------------------------------
# Handle Native Streamlit Guest Landing Page (From Email Clicks)
# ---------------------------------------------------------
query_params = st.query_params
if "guest" in query_params and "rsvp" in query_params:
    guest_name_param = query_params["guest"]
    rsvp_param = query_params["rsvp"]
    
    try:
        requests.post(APPS_SCRIPT_URL, json={
            "action": "update_rsvp", 
            "name": guest_name_param, 
            "confirmation": rsvp_param
        }, timeout=5)
    except Exception:
        pass
    
    st.markdown("<h1 style='text-align: center;'>✨ Response Recorded! ✨</h1>", unsafe_allow_html=True)
    st.balloons()
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if rsvp_param == "Attending":
            st.success(f"🎉 **Thank you, {guest_name_param}!**\n\nYour response has been recorded as **Attending**.")
            st.markdown("---")
            st.subheader("🎟️ Your Official Entry QR Ticket")
            
            qr = qrcode.QRCode(version=1, box_size=8, border=2)
            qr.add_data(f"WEDDING_TICKET:{guest_name_param}")
            qr.make(fit=True)
            img = qr.make_image(fill_color="#8B0032", back_color
