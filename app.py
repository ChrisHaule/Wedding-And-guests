import io
import json
import smtplib
import ssl
import time
import urllib.parse
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formatdate, make_msgid
from zoneinfo import ZoneInfo

import pandas as pd
import qrcode
import requests
import streamlit as st

st.set_page_config(
    page_title="BRIDAL AND BEYOND - WEDDING MANAGEMENT",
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
        font-size: 2.35rem;
        font-weight: 700;
        margin-bottom: 4px;
        line-height: 1.2;
    }
    .brand-sub {
        text-align: center;
        font-family: 'Playfair Display', serif, sans-serif;
        color: #8B0032;
        font-size: 1.65rem;
        font-weight: 600;
        letter-spacing: 1px;
        margin-top: 4px;
        margin-bottom: 6px;
        line-height: 1.2;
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

DEFAULT_SUBJECT = "💍 You're Invited: BRIDAL AND BEYOND - WEDDING MANAGEMENT"
DEFAULT_WORDS = (
    "BRIDAL AND BEYOND\n"
    "WEDDING MANAGEMENT\n"
    "Dear {guest_name},\n"
    "You are cordially invited to celebrate the Wedding Ceremony with us!\n"
    "Please let us know if you will be attending by clicking below:\n"
    "✓ Will Attend\n"
    "✗ Won't Attend\n"
    'Clicking "Will Attend" will display your official event QR entry ticket.\n'
    "BRIDAL AND BEYOND — WEDDING MANAGEMENT"
)

st.session_state.setdefault("email_subject_template", DEFAULT_SUBJECT)
st.session_state.setdefault("email_words_template", DEFAULT_WORDS)
st.session_state.setdefault("last_scanned", "")


def reset_email_defaults():
    st.session_state["email_subject_template"] = DEFAULT_SUBJECT
    st.session_state["email_words_template"] = DEFAULT_WORDS


def qr_png(payload_text):
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(payload_text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#8B0032", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def post_sheet(data):
    return requests.post(APPS_SCRIPT_URL, json=data, timeout=10)


qp = st.query_params
if "guest" in qp and "rsvp" in qp:
    g_name = qp["guest"]
    rsvp_val = qp["rsvp"]
    try:
        post_sheet({"action": "update_rsvp", "name": g_name, "confirmation": rsvp_val})
    except Exception:
        pass

    st.markdown("<h1 style='text-align: center;'>✨ Response Recorded! ✨</h1>", unsafe_allow_html=True)
    st.balloons()
    _, center, _ = st.columns([1, 2, 1])
    with center:
        if rsvp_val == "Attending":
            st.success(f"🎉 **Thank you, {g_name}!**\n\nRecorded as **Attending**.")
            st.markdown("---")
            st.subheader("🎟️ Your Official Entry QR Ticket")
            st.image(qr_png(f"WEDDING_TICKET:{g_name}"), caption=f"Ticket for {g_name}", width=280)
            st.info("📌 Please screenshot or save this QR code for event entry.")
        else:
            st.warning(f"Thank you, **{g_name}**. Recorded as **Not Attending**.")
    st.stop()


st.markdown("<h1 class='main-title'>💍 BRIDAL AND BEYOND</h1>", unsafe_allow_html=True)
st.markdown("<p class='brand-sub'>WEDDING MANAGEMENT</p>", unsafe_allow_html=True)
st.markdown("<p class='sub-title'>✨ Live Guest & Invitation Portal ✨</p>", unsafe_allow_html=True)


def load_guests():
    try:
        resp = requests.get(APPS_SCRIPT_URL, timeout=10)
        if resp.status_code == 200:
            rows = resp.json()
            if len(rows) > 1:
                df_in = pd.DataFrame(rows[1:], columns=rows[0])
                for c in COLS:
                    if c not in df_in.columns:
                        df_in[c] = "-"
                return df_in[COLS]
    except Exception:
        pass
    return pd.DataFrame(columns=COLS)


def render_email_plain(words_text, guest_name, attend_url, decline_url):
    rendered = words_text.replace("{guest_name}", str(guest_name))
    return (
        f"{rendered}\n\n"
        f"Will Attend: {attend_url}\n"
        f"Won't Attend: {decline_url}\n"
    )


def render_email_html(words_text, guest_name, attend_url, decline_url):
    defaults = DEFAULT_WORDS.splitlines()
    lines = [ln.strip() for ln in words_text.splitlines()]
    while len(lines) < len(defaults):
        lines.append(defaults[len(lines)])

    name_str = str(guest_name)
    title_txt = (lines[0] or "BRIDAL AND BEYOND").replace("{guest_name}", name_str)
    sub_txt = (lines[1] or "WEDDING MANAGEMENT").replace("{guest_name}", name_str)
    greet_txt = lines[2].replace("{guest_name}", name_str)

    msg_lines = [ln.replace("{guest_name}", name_str) for ln in (lines[3:5] + lines[9:]) if ln]
    msg_txt = "<br>".join(msg_lines)

    attend_txt = (lines[5] or "✓ Will Attend").replace("{guest_name}", name_str)
    decline_txt = (lines[6] or "✗ Won't Attend").replace("{guest_name}", name_str)
    note_txt = lines[7].replace("{guest_name}", name_str)
    foot_txt = lines[8].replace("{guest_name}", name_str)

    return (
        '<html><body style="font-family: Arial, sans-serif; background-color: #2b2b2b; padding: 20px; margin: 0;">'
        '<div style="max-width: 450px; margin: 0 auto; background: #1e1e1e; padding: 30px; '
        'border-radius: 12px; border: 1px solid #333; text-align: center; color: #ffffff;">'
        f'<h1 style="color: #f7a8b8; margin-bottom: 4px;">{title_txt}</h1>'
        '<p style="font-size: 14px; color: #f7a8b8; margin-top: 0; margin-bottom: 16px; '
        f'letter-spacing: 1px;">{sub_txt}</p>'
        f'<p style="font-size: 16px; color: #dddddd;">{greet_txt}</p>'
        f'<p style="font-size: 14px; color: #bbbbbb; line-height: 1.5;">{msg_txt}</p>'
        '<div style="margin: 25px 0;">'
        f'<a href="{attend_url}" target="_blank" style="background-color: #28a745; color: white; '
        'padding: 12px 24px; text-decoration: none; border-radius: 8px; font-weight: bold; '
        f'display: block; margin-bottom: 10px;">{attend_txt}</a>'
        f'<a href="{decline_url}" target="_blank" style="background-color: #e65c65; color: white; '
        f'padding: 12px 24px; text-decoration: none; border-radius: 8px; font-weight: bold; display: block;">{decline_txt}</a>'
        "</div>"
        f'<p style="font-size: 12px; color: #888888;">{note_txt}</p>'
        '<hr style="border: none; border-top: 1px solid #333333; margin-top: 25px;">'
        f'<p style="font-size: 12px; color: #777777;">{foot_txt}</p>'
        "</div></body></html>"
    )


def send_invite_email(to_email, guest_name, subj_tpl, words_tpl):
    try:
        sender = st.secrets["email"]["sender_email"]
        pwd = st.secrets["email"]["sender_password"]
        host = st.secrets["email"].get("smtp_server", "smtp.gmail.com")
        port = int(st.secrets["email"].get("smtp_port", 587))
        display_name = st.secrets["email"].get("sender_name", "BRIDAL AND BEYOND")

        enc_name = urllib.parse.quote(guest_name)
        attend_url = f"{APP_URL}?guest={enc_name}&rsvp=Attending"
        decline_url = f"{APP_URL}?guest={enc_name}&rsvp=Not%20Attending"

        msg = MIMEMultipart("alternative")
        msg["From"] = f"{display_name} <{sender}>"
        msg["To"] = to_email
        msg["Reply-To"] = sender
        msg["Date"] = formatdate(localtime=True)
        msg["Message-ID"] = make_msgid()
        msg["Subject"] = subj_tpl.replace("{guest_name}", str(guest_name))

        plain_body = render_email_plain(words_tpl, guest_name, attend_url, decline_url)
        html_body = render_email_html(words_tpl, guest_name, attend_url, decline_url)
        msg.attach(MIMEText(plain_body, "plain", "utf-8"))
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        ctx = ssl.create_default_context()
        with smtplib.SMTP(host, port) as srv:
            srv.starttls(context=ctx)
            srv.login(sender, pwd)
            srv.sendmail(sender, to_email, msg.as_string())
        return True, "Success"
    except Exception as exc:
        return False, str(exc)


df = load_guests()

m1, m2, m3 = st.columns(3)
m1.metric("Total Invited", len(df))
m2.metric("Attending Confirmed", len(df[df["Confirmation"] == "Attending"]) if not df.empty else 0)
m3.metric("Checked-In at Event", len(df[df["Status"] == "Arrived"]) if not df.empty else 0)
st.markdown("---")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📋 Live Guest Directory",
    "➕ Add New Guest",
    "✉️ Send Digital Invites & RSVP",
    "🎟️ QR Code Tickets",
    "📷 Scan QR Ticket",
])

with tab1:
    st.subheader("📋 Live Guest Directory")
    if st.button("🔄 Refresh Data"):
        st.rerun()

    q = st.text_input("🔍 Search guest name:", "")
    view_df = df.copy()
    if q and not view_df.empty:
        view_df = view_df[view_df["Guest Name"].astype(str).str.contains(q, case=False, na=False)]
    st.dataframe(view_df, use_container_width=True)

    st.markdown("---")
    st.subheader("🗑️ Delete Guest from Directory & Sheet")
    guests = [g for g in df["Guest Name"].dropna().tolist() if str(g).strip()] if not df.empty else []
    if guests:
        c_sel, c_btn = st.columns([3, 1])
        with c_sel:
            target = st.selectbox("Select Guest to Remove:", guests, key="del_guest")
        with c_btn:
            st.write("")
            st.write("")
            if st.button("❌ Delete Guest"):
                try:
                    post_sheet({"action": "delete_guest", "name": target})
                    st.success(f"🗑️ Removed {target}!")
                    time.sleep(1)
                    st.rerun()
                except Exception as exc:
                    st.error(f"Failed to delete guest: {exc}")
    else:
        st.info("No guests currently in the directory.")

with tab2:
    st.subheader("➕ Add New Guest")
    with st.form("add_guest_form", clear_on_submit=True):
        g_name = st.text_input("Guest Name*")
        g_phone = st.text_input("Phone Number")
        g_email = st.text_input("Guest Email")
        if st.form_submit_button("Add Guest to List"):
            if g_name.strip():
                try:
                    post_sheet({
                        "action": "add_guest",
                        "name": g_name.strip(),
                        "phone": g_phone.strip() or "-",
                        "email": g_email.strip() or "-",
                    })
                    st.success(f"🎉 {g_name} added successfully!")
                    time.sleep(1)
                    st.rerun()
                except Exception as exc:
                    st.error(f"Failed to save guest: {exc}")
            else:
                st.error("Please enter a guest name.")

with tab3:
    st.subheader("✉️ Send Digital Invites & RSVP Management")

    with st.expander("✏️ Customize Email Invitation Words (Optional)", expanded=False):
        st.caption(
            "Edit only the words shown in the email. Keep `{guest_name}` where you want "
            "the guest's name inserted. Fonts, colors, layout, and buttons stay unchanged."
        )
        st.text_input("Email Subject:", key="email_subject_template")
        st.text_area("Email Words (line by line):", key="email_words_template", height=240)

        col_rst, col_prev = st.columns([1, 3])
        with col_rst:
            st.button("↩️ Reset to Default Words", on_click=reset_email_defaults)
        with col_prev:
            st.markdown("**Live Preview (Sample Guest):**")
            preview = render_email_html(
                st.session_state.get("email_words_template", DEFAULT_WORDS),
                "Sample Guest",
                "#",
                "#",
            )
            st.components.v1.html(preview, height=390, scrolling=True)

    st.markdown("---")
    st.markdown("### 📢 Bulk Email Dispatcher")
    if st.button("📩 Send Invites to ALL Guests At Once"):
        if df.empty:
            st.warning("Guest list is currently empty.")
        else:
            valid = df[df["Email"].str.contains("@", na=False)].reset_index(drop=True)
            if valid.empty:
                st.error("No guests found with valid email addresses.")
            else:
                sent = 0
                bar = st.progress(0)
                status = st.empty()
                subj_now = st.session_state.get("email_subject_template", DEFAULT_SUBJECT)
                words_now = st.session_state.get("email_words_template", DEFAULT_WORDS)
                for i, r in valid.iterrows():
                    status.text(f"Sending invitation to {r['Guest Name']} ({r['Email']})...")
                    ok, _ = send_invite_email(r["Email"], r["Guest Name"], subj_now, words_now)
                    if ok:
                        sent += 1
                    bar.progress((i + 1) / len(valid))
                    time.sleep(2.0)
                status.empty()
                bar.empty()
                st.success(f"🎉 Batch complete! Sent {sent} emails successfully.")

    st.markdown("---")
    st.markdown("### 👤 Individual Guest Options")
    guests = [g for g in df["Guest Name"].dropna().tolist() if str(g).strip()] if not df.empty else []
    if guests:
        picked = st.selectbox("Select Guest for Single Invite / RSVP:", guests)
        match = df[df["Guest Name"] == picked]
        if not match.empty:
            row = match.iloc[0]
            st.write(f"**Confirmation Status:** `{row.get('Confirmation', 'Pending')}`")
            st.write(f"**Phone Number:** `{row.get('Phone Number', '-')}`")
            st.write(f"**Email Address:** `{row.get('Email', '-')}`")

            b1, b2 = st.columns(2)
            with b1:
                if st.button("👍 Mark as Attending"):
                    post_sheet({"action": "update_rsvp", "name": picked, "confirmation": "Attending"})
                    st.success("Updated to Attending!")
                    time.sleep(1)
                    st.rerun()
            with b2:
                if st.button("👎 Mark as Not Attending"):
                    post_sheet({"action": "update_rsvp", "name": picked, "confirmation": "Not Attending"})
                    st.error("Updated to Not Attending.")
                    time.sleep(1)
                    st.rerun()

            st.markdown("---")
            addr = row.get("Email", "-")
            if st.button("🚀 Send Single Email Invitation"):
                if addr and addr != "-":
                    ok, err = send_invite_email(
                        addr,
                        picked,
                        st.session_state.get("email_subject_template", DEFAULT_SUBJECT),
                        st.session_state.get("email_words_template", DEFAULT_WORDS),
                    )
                    if ok:
                        st.success(f"Invitation sent to {addr}!")
                    else:
                        st.error(f"Failed to send: {err}")
                else:
                    st.error("Please enter a valid email address for this guest.")

with tab4:
    st.subheader("🎟️ Generate Guest QR Ticket")
    guests = [g for g in df["Guest Name"].dropna().tolist() if str(g).strip()] if not df.empty else []
    if guests:
        qr_guest = st.selectbox("Select guest:", guests, key="qr_select")
        if qr_guest:
            st.image(qr_png(f"WEDDING_TICKET:{qr_guest}"), caption=f"Ticket for {qr_guest}", width=250)

with tab5:
    st.subheader("📷 Scan Ticket QR Code")
    st.markdown("Take a photo of the guest's QR ticket to verify entry automatically.")
    cam_photo = st.camera_input("Scan QR Code via Camera")
    scanned = ""

    if cam_photo is not None:
        try:
            import cv2
            import numpy as np

            arr = np.asarray(bytearray(cam_photo.read()), dtype=np.uint8)
            img_cv = cv2.imdecode(arr, 1)
            data, _, _ = cv2.QRCodeDetector().detectAndDecode(img_cv)
            if data:
                scanned = data
            else:
                st.warning("⚠️ No QR code detected. Ensure it is clear, well-lit, and in focus.")
        except Exception as exc:
            st.error(f"Error reading image: {exc}")

    manual_txt = st.text_input("Or paste/type scanned QR ticket data manually:", "")
    if manual_txt:
        scanned = manual_txt

    last_scanned_val = st.session_state.get("last_scanned", "")
    if scanned and scanned != last_scanned_val:
        if scanned.startswith("WEDDING_TICKET:"):
            st.session_state["last_scanned"] = scanned
            guest_scanned = scanned.split(":", 1)[1].strip()
            now_eat = datetime.now(ZoneInfo("Africa/Dar_es_Salaam")).strftime("%Y-%m-%d %H:%M:%S")
            try:
                res = post_sheet({"action": "check_in_guest", "name": guest_scanned, "time": now_eat}).json()
                status_code = res.get("status")
                chk_time = res.get("time")

                if status_code == "success":
                    st.success(
                        f"✅ **CHECK-IN SUCCESSFUL!**\n\n"
                        f"Welcome to **BRIDAL AND BEYOND — WEDDING MANAGEMENT**, **{guest_scanned}**!\n\n"
                        f"🕒 Checked in at: {chk_time}"
                    )
                    time.sleep(3)
                    st.session_state["last_scanned"] = ""
                    st.rerun()
                elif status_code == "already_checked_in":
                    st.warning(
                        f"⚠️ **ALREADY CHECKED IN!**\n\n"
                        f"**{guest_scanned}** has already entered the venue.\n\n"
                        f"🕒 Original check-in time: {chk_time}"
                    )
                else:
                    st.error(f"❌ **GUEST NOT FOUND:** '{guest_scanned}' is not in the guest list.")
            except Exception as exc:
                st.error(f"Error communicating with Google Sheets: {exc}")
        else:
            st.error(f"❌ **Invalid Ticket:** '{scanned}' is not a valid wedding QR code.")
