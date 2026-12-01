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
    """,
    unsafe_allow_html=True
)

APPS_SCRIPT_URL = (
    "https://script.google.com/macros/s/"
    "AKfycbzvMOi_bDLKzHSTZ8TqveJpi-qjPnTXqcU5qpb5tdT3RYOEZbNz8P2xKPmH60BlUe600g/exec"
)
STREAMLIT_BASE_URL = "https://wedding-and-guests-qbguhu8allp6ontujnq4ah.streamlit.app/"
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


def make_qr_png(ticket_value):
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(ticket_value)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#8B0032", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# ---------------------------------------------------------
# Handle Native Streamlit Guest Landing Page (From Email Clicks)
# ---------------------------------------------------------
query_params = st.query_params
if "guest" in query_params and "rsvp" in query_params:
    guest_name_param = query_params["guest"]
    rsvp_param = query_params["rsvp"]

    try:
        requests.post(
            APPS_SCRIPT_URL,
            json={
                "action": "update_rsvp",
                "name": guest_name_param,
                "confirmation": rsvp_param
            },
            timeout=5
        )
    except Exception:
        pass

    st.markdown("<h1 style='text-align: center;'>✨ Response Recorded! ✨</h1>", unsafe_allow_html=True)
    st.balloons()

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if rsvp_param == "Attending":
            st.success(
                f"🎉 **Thank you, {guest_name_param}!**\n\n"
                "Your response has been recorded as **Attending**."
            )
            st.markdown("---")
            st.subheader("🎟️ Your Official Entry QR Ticket")
            qr_bytes = make_qr_png(f"WEDDING_TICKET:{guest_name_param}")
            st.image(qr_bytes, caption=f"Entry Ticket for {guest_name_param}", width=280)
            st.info("📌 Please screenshot or save this QR code to present at the event entrance.")
        else:
            st.warning(
                f"Thank you, **{guest_name_param}**. "
                "Your response has been recorded as **Not Attending**. We appreciate your warm wishes!"
            )

    st.stop()

# ---------------------------------------------------------
# Main Header
# ---------------------------------------------------------
st.markdown("<h1 class='main-title'>💍 BRIDAL AND BEYOND</h1>", unsafe_allow_html=True)
st.markdown("<p class='brand-sub'>wedding management</p>", unsafe_allow_html=True)
st.markdown("<p class='sub-title'>✨ Live Guest & Invitation Portal ✨</p>", unsafe_allow_html=True)


def fetch_live_data():
    try:
        response = requests.get(APPS_SCRIPT_URL, timeout=10)
        if response.status_code == 200:
            raw_data = response.json()
            if len(raw_data) > 1:
                df_data = pd.DataFrame(raw_data[1:], columns=raw_data[0])
                for col in REQUIRED_COLS:
                    if col not in df_data.columns:
                        df_data[col] = "-"
                return df_data[REQUIRED_COLS]
        return pd.DataFrame(columns=REQUIRED_COLS)
    except Exception:
        return pd.DataFrame(columns=REQUIRED_COLS)


def build_email_html(words_text, guest_name, attend_url, decline_url):
    default_lines = DEFAULT_EMAIL_WORDS.splitlines()
    lines = [line.strip() for line in words_text.splitlines()]

    while len(lines) < len(default_lines):
        lines.append(default_lines[len(lines)])

    g_name = str(guest_name)
    title_text = (lines[0] if lines[0] else "BRIDAL AND BEYOND").replace("{guest_name}", g_name)
    subtitle_text = (lines[1] if lines[1] else "wedding management").replace("{guest_name}", g_name)
    greeting_text = lines[2].replace("{guest_name}", g_name)

    body_parts = []
    for line in lines[3:5]:
        if line:
            body_parts.append(line.replace("{guest_name}", g_name))
    for line in lines[9:]:
        if line:
            body_parts.append(line.replace("{guest_name}", g_name))
    message_text = "<br>".join(body_parts)

    attend_label = (lines[5] if lines[5] else "✓ Will Attend").replace("{guest_name}", g_name)
    decline_label = (lines[6] if lines[6] else "✗ Won't Attend").replace("{guest_name}", g_name)
    note_text = lines[7].replace("{guest_name}", g_name)
    footer_text = lines[8].replace("{guest_name}", g_name)

    return f"""<html>
  <body style="font-family: Arial, sans-serif; background-color: #2b2b2b; padding: 20px; margin: 0;">
    <div style="max-width: 450px; margin: 0 auto; background: #1e1e1e; padding: 30px; border-radius: 12px; border: 1px solid #333; text-align: center; color: #ffffff;">
      <h1 style="color: #f7a8b8; margin-bottom: 4px;">{title_text}</h1>
      <p style="font-size: 14px; color: #f7a8b8; margin-top: 0; margin-bottom: 16px; letter-spacing: 1px;">{subtitle_text}</p>
      <p style="font-size: 16px; color: #dddddd;">{greeting_text}</p>
      <p style="font-size: 14px; color: #bbbbbb; line-height: 1.5;">
        {message_text}
      </p>

      <div style="margin: 25px 0;">
        <a href="{attend_url}" target="_blank" style="background-color: #28a745; color: white; padding: 12px 24px; text-decoration: none; border-radius: 8px; font-weight: bold; display: block; margin-bottom: 10px;">
          {attend_label
