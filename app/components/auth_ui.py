import time
import requests
import streamlit as st


def _check_backend_health(api_url: str) -> dict:
    base_url = api_url.replace("/api/v1", "")
    try:
        resp = requests.get(f"{base_url}/health", timeout=2)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return {}


def _password_strength(password: str) -> tuple[float, str]:
    if not password:
        return 0.0, ""
    score = 0
    if len(password) >= 6:
        score += 1
    if len(password) >= 10:
        score += 1
    if any(c.isdigit() for c in password):
        score += 1
    if any(c.isupper() for c in password) and any(c.islower() for c in password):
        score += 1
    if any(not c.isalnum() for c in password):
        score += 1

    if score <= 2:
        return 0.33, "Weak (add numbers, capitals, or symbols)"
    if score <= 3:
        return 0.66, "Fair (good, could be stronger)"
    return 1.0, "Strong password"


def _login_with_credentials(api_url: str, identifier: str, password: str) -> tuple[bool, str]:
    try:
        resp = requests.post(
            f"{api_url}/auth/login",
            data={"username": identifier.strip(), "password": password},
            timeout=10,
        )
        if resp.status_code == 200:
            st.session_state.token = resp.json().get("access_token")
            return True, ""
        return False, "Invalid username/email or password."
    except requests.exceptions.ConnectionError:
        return False, "Backend server is offline. Start it using '.\\start_atlasmind.ps1'."
    except Exception as exc:
        return False, f"Connection failed: {exc}"


def render_auth_portal(api_url: str):
    """Renders a top-aligned split-screen Authentication Portal with Password & Email-OTP Login, Sign Up, and OTP Recovery."""

    health = _check_backend_health(api_url)
    backend_online = health.get("status") == "healthy"
    db_mode = health.get("database", "Offline")

    left_col, _, right_col = st.columns([1.12, 0.08, 1.05], vertical_alignment="top")

    # Left Column: Brand Identity & Platform Overview
    with left_col:
        st.markdown(
            "<div style='display:flex;align-items:center;gap:12px;'>"
            "<span style='font-size:2.8rem;line-height:1;'>🌌</span>"
            "<span class='premium-header'>AtlasMind AI</span>"
            "</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<p class='sub-header'>Unified Multimodal Cognitive Intelligence Platform — accessible anywhere with real OTP security.</p>",
            unsafe_allow_html=True,
        )

        status_badge = f"🟢 System Online · DB: {db_mode}" if backend_online else "🔴 Backend Offline · Run start_atlasmind.ps1"
        st.caption(status_badge)

        f1, f2 = st.columns(2)
        with f1:
            with st.container(border=True):
                st.markdown("**👁️ Vision & Speech**")
                st.caption("YOLOv8n object/video tracking & Groq Whisper v3 transcription.")
            with st.container(border=True):
                st.markdown("**🕸️ Knowledge Graph**")
                st.caption("spaCy entity & dependency relation mapping with interactive visuals.")
        with f2:
            with st.container(border=True):
                st.markdown("**💬 RAG Language Engine**")
                st.caption("Qdrant vector search paired with Groq Llama 3 reasoning.")
            with st.container(border=True):
                st.markdown("**📈 Predictive & Agents**")
                st.caption("Prophet forecasting, anomaly scans & multi-agent decisions.")

        st.caption("🔒 Protected by Bcrypt Hashing · 6-Digit Email OTP · Stateless HS256 JWT Sessions")

    # Right Column: Ordered, Real Auth Portal
    with right_col:
        with st.container(border=True):
            st.subheader("Access Workspace")
            tab_login, tab_signup, tab_recover = st.tabs(
                ["🔑 Sign In", "✨ Create Account", "🛠️ Recover Access"]
            )

            # 1. SIGN IN (Password OR 6-Digit Email OTP)
            with tab_login:
                login_method = st.radio(
                    "Sign-in method",
                    ["Password Sign In", "Email OTP Sign In"],
                    horizontal=True,
                )

                if login_method == "Password Sign In":
                    with st.form("login_form", clear_on_submit=False):
                        identifier = st.text_input(
                            "Username or Email",
                            placeholder="Enter your username or email",
                            key="login_identifier",
                        )
                        password = st.text_input(
                            "Password",
                            type="password",
                            placeholder="Enter your password",
                            key="login_password",
                        )
                        submitted = st.form_submit_button("Sign In", use_container_width=True)

                    if submitted:
                        if not identifier.strip() or not password:
                            st.warning("Please enter both your username/email and password.")
                        else:
                            with st.spinner("Authenticating credentials..."):
                                ok, err = _login_with_credentials(api_url, identifier, password)
                            if ok:
                                st.rerun()
                            else:
                                st.error(err)
                else:
                    if "login_otp_target" not in st.session_state:
                        st.session_state.login_otp_target = None

                    if not st.session_state.login_otp_target:
                        otp_identifier = st.text_input(
                            "Registered Email or Username",
                            placeholder="e.g., somaanil14@gmail.com",
                            key="login_otp_id",
                        )
                        if st.button("Send 6-Digit Login OTP", use_container_width=True):
                            if otp_identifier.strip():
                                with st.spinner("Sending login OTP to email..."):
                                    try:
                                        resp = requests.post(
                                            f"{api_url}/auth/send-login-otp",
                                            json={"identifier": otp_identifier.strip()},
                                            timeout=15,
                                        )
                                        if resp.status_code == 200:
                                            body = resp.json()
                                            if body.get("sent", True):
                                                st.session_state.login_otp_target = otp_identifier.strip()
                                                st.success("6-digit Login OTP sent to your registered email!")
                                                st.rerun()
                                            else:
                                                st.warning(body.get("message"))
                                        else:
                                            st.error(resp.json().get("detail", "Failed to send OTP email."))
                                    except requests.exceptions.ConnectionError:
                                        st.error("Backend server is offline.")
                                    except Exception as exc:
                                        st.error(f"Request failed: {exc}")
                            else:
                                st.warning("Please enter your registered email or username.")
                    else:
                        st.info(f"Enter the 6-digit OTP sent to {st.session_state.login_otp_target}")
                        otp_code = st.text_input("6-Digit OTP", key="login_otp_code")
                        c1, c2 = st.columns(2)
                        if c1.button("Verify OTP & Sign In", use_container_width=True):
                            if otp_code.strip():
                                try:
                                    resp = requests.post(
                                        f"{api_url}/auth/login-otp",
                                        json={
                                            "identifier": st.session_state.login_otp_target,
                                            "code": otp_code.strip(),
                                        },
                                        timeout=10,
                                    )
                                    if resp.status_code == 200:
                                        st.session_state.token = resp.json().get("access_token")
                                        st.session_state.login_otp_target = None
                                        st.rerun()
                                    else:
                                        st.error(resp.json().get("detail", "Invalid or expired OTP."))
                                except Exception as exc:
                                    st.error(f"Verification failed: {exc}")
                            else:
                                st.warning("Please enter the 6-digit OTP.")
                        if c2.button("Change Email / Resend", use_container_width=True):
                            st.session_state.login_otp_target = None
                            st.rerun()

                st.caption("Forgot password, email, or username? Use **🛠️ Recover Access** above.")

            # 2. CREATE ACCOUNT (Anyone worldwide can register & enter immediately)
            with tab_signup:
                st.caption("Register your personal account to get started.")
                u_col, e_col = st.columns(2)
                new_username = u_col.text_input("Username", placeholder="e.g., anil_2026", key="reg_user")
                new_email = e_col.text_input("Email Address", placeholder="you@example.com", key="reg_email")

                p_col, cp_col = st.columns(2)
                new_password = p_col.text_input("Password (6+ chars)", type="password", key="reg_pass")
                confirm_password = cp_col.text_input("Confirm Password", type="password", key="reg_pass_confirm")

                new_role = st.selectbox(
                    "Workspace Role",
                    ["Standard User", "Researcher", "Analyst", "Admin"],
                    key="reg_role",
                )

                if new_password:
                    strength_val, strength_msg = _password_strength(new_password)
                    st.progress(strength_val, text=strength_msg)

                if st.button("Create Account & Enter", use_container_width=True):
                    if not new_username.strip() or not new_email.strip() or not new_password:
                        st.warning("Please fill in username, email, and password.")
                    elif "@" not in new_email or "." not in new_email:
                        st.warning("Please enter a valid email address.")
                    elif len(new_password) < 6:
                        st.warning("Password must be at least 6 characters long.")
                    elif new_password != confirm_password:
                        st.error("Passwords do not match.")
                    else:
                        with st.spinner("Provisioning account..."):
                            try:
                                reg_resp = requests.post(
                                    f"{api_url}/auth/register",
                                    json={
                                        "username": new_username.strip(),
                                        "email": new_email.strip(),
                                        "password": new_password,
                                        "role": new_role,
                                    },
                                    timeout=10,
                                )
                                if reg_resp.status_code == 201:
                                    ok, _ = _login_with_credentials(api_url, new_username.strip(), new_password)
                                    if ok:
                                        st.success("Account created! Entering workspace...")
                                        time.sleep(0.4)
                                        st.rerun()
                                    else:
                                        st.success("Account created! Please sign in on the Sign In tab.")
                                else:
                                    detail = reg_resp.json().get("detail", reg_resp.text)
                                    if "already registered" in str(detail).lower():
                                        st.warning(
                                            "This email or username is already registered. "
                                            "Use '🔑 Sign In' (with Password or Email OTP) or '🛠️ Recover Access'."
                                        )
                                    else:
                                        st.error(f"Registration failed: {detail}")
                            except requests.exceptions.ConnectionError:
                                st.error("Backend server is offline. Start it using '.\\start_atlasmind.ps1'.")
                            except Exception as exc:
                                st.error(f"Connection failed: {exc}")

            # 3. ACCOUNT RECOVERY (OTP Password Reset, OTP Email Change, Username & Email Hint)
            with tab_recover:
                recovery_mode = st.radio(
                    "Choose recovery option",
                    ["Reset Password (OTP)", "Change / Recover Email (OTP)", "Recover Username"],
                    horizontal=True,
                )

                if recovery_mode == "Reset Password (OTP)":
                    if "reset_target" not in st.session_state:
                        st.session_state.reset_target = None

                    if not st.session_state.reset_target:
                        reset_identifier = st.text_input(
                            "Registered Email or Username",
                            placeholder="e.g., somaanil14@gmail.com",
                            key="reset_identifier",
                        )
                        if st.button("Send Password Reset OTP", use_container_width=True):
                            if reset_identifier.strip():
                                payload = (
                                    {"email": reset_identifier.strip()}
                                    if "@" in reset_identifier
                                    else {"username": reset_identifier.strip()}
                                )
                                with st.spinner("Sending 6-digit OTP..."):
                                    try:
                                        resp = requests.post(
                                            f"{api_url}/auth/forgot-password",
                                            json=payload,
                                            timeout=15,
                                        )
                                        if resp.status_code == 200:
                                            body = resp.json()
                                            if body.get("sent", True):
                                                st.success("6-digit OTP sent to your registered email inbox.")
                                                st.session_state.reset_target = reset_identifier.strip()
                                                st.rerun()
                                            else:
                                                st.warning(body.get("message"))
                                        else:
                                            st.error(resp.json().get("detail", "Could not send OTP email."))
                                    except requests.exceptions.ConnectionError:
                                        st.error("Backend server is offline.")
                                    except Exception as exc:
                                        st.error(f"Request failed: {exc}")
                            else:
                                st.warning("Please enter your registered email or username.")
                    else:
                        st.info(f"Enter the 6-digit OTP sent for: {st.session_state.reset_target}")
                        verification_code = st.text_input("6-Digit OTP", key="reset_code_input")
                        reset_new_password = st.text_input("New Password (min 6 chars)", type="password", key="reset_new_pw")
                        if reset_new_password:
                            s_val, s_msg = _password_strength(reset_new_password)
                            st.progress(s_val, text=s_msg)
                        b1, b2 = st.columns(2)
                        if b1.button("Verify OTP & Reset Password", use_container_width=True):
                            if verification_code.strip() and len(reset_new_password) >= 6:
                                try:
                                    resp = requests.post(
                                        f"{api_url}/auth/reset-password",
                                        json={
                                            "email": st.session_state.reset_target,
                                            "code": verification_code.strip(),
                                            "new_password": reset_new_password,
                                        },
                                        timeout=10,
                                    )
                                    if resp.status_code == 200:
                                        ok, _ = _login_with_credentials(
                                            api_url, st.session_state.reset_target, reset_new_password
                                        )
                                        st.session_state.reset_target = None
                                        if ok:
                                            st.success("Password updated! Signing you in...")
                                            time.sleep(0.5)
                                            st.rerun()
                                        else:
                                            st.success("Password reset! You can now sign in.")
                                    else:
                                        st.error(resp.json().get("detail", "Reset failed."))
                                except Exception as exc:
                                    st.error(f"Request failed: {exc}")
                            else:
                                st.warning("Enter the 6-digit OTP and a password of at least 6 characters.")
                        if b2.button("Start Over", use_container_width=True):
                            st.session_state.reset_target = None
                            st.rerun()

                elif recovery_mode == "Change / Recover Email (OTP)":
                    if "email_otp_pending" not in st.session_state:
                        st.session_state.email_otp_pending = None

                    if not st.session_state.email_otp_pending:
                        st.caption("Forgot your old email? Verify your Username & Password to bind a new Email with an OTP.")
                        u_in = st.text_input("Your Username", key="chg_email_user")
                        p_in = st.text_input("Your Password", type="password", key="chg_email_pass")
                        ne_in = st.text_input("New Email Address", placeholder="new_email@gmail.com", key="chg_email_new")

                        c1, c2 = st.columns(2)
                        if c1.button("Send OTP to New Email", use_container_width=True):
                            if u_in.strip() and p_in and ne_in.strip():
                                with st.spinner("Sending 6-digit OTP to new email..."):
                                    try:
                                        resp = requests.post(
                                            f"{api_url}/auth/request-email-reset-otp",
                                            json={
                                                "username": u_in.strip(),
                                                "password": p_in,
                                                "new_email": ne_in.strip(),
                                            },
                                            timeout=15,
                                        )
                                        if resp.status_code == 200:
                                            st.session_state.email_otp_pending = {
                                                "username": u_in.strip(),
                                                "new_email": ne_in.strip(),
                                            }
                                            st.success(f"6-digit OTP sent to {ne_in.strip()}!")
                                            st.rerun()
                                        else:
                                            st.error(resp.json().get("detail", "Could not send OTP."))
                                    except requests.exceptions.ConnectionError:
                                        st.error("Backend server is offline.")
                                    except Exception as exc:
                                        st.error(f"Request failed: {exc}")
                            else:
                                st.warning("Enter your username, current password, and new email.")
                        if c2.button("Show Masked Email Hint", use_container_width=True):
                            if u_in.strip():
                                try:
                                    resp = requests.post(
                                        f"{api_url}/auth/forgot-email",
                                        json={"username": u_in.strip()},
                                        timeout=10,
                                    )
                                    hint = resp.json().get("masked_email")
                                    if hint:
                                        st.info(f"Current email hint: **{hint}**")
                                    else:
                                        st.info("No matching username found.")
                                except Exception as exc:
                                    st.error(f"Lookup failed: {exc}")
                            else:
                                st.warning("Enter your username first.")
                    else:
                        pending = st.session_state.email_otp_pending
                        st.info(f"Enter the 6-digit OTP sent to {pending['new_email']}")
                        e_otp = st.text_input("6-Digit OTP", key="confirm_email_otp_input")
                        b1, b2 = st.columns(2)
                        if b1.button("Verify OTP & Update Email", use_container_width=True):
                            if e_otp.strip():
                                try:
                                    resp = requests.post(
                                        f"{api_url}/auth/confirm-email-reset-otp",
                                        json={
                                            "username": pending["username"],
                                            "new_email": pending["new_email"],
                                            "code": e_otp.strip(),
                                        },
                                        timeout=10,
                                    )
                                    if resp.status_code == 200:
                                        st.session_state.token = resp.json().get("access_token")
                                        st.session_state.email_otp_pending = None
                                        st.success("Email updated via OTP! Signing you in...")
                                        time.sleep(0.5)
                                        st.rerun()
                                    else:
                                        st.error(resp.json().get("detail", "Invalid or expired OTP."))
                                except Exception as exc:
                                    st.error(f"Verification failed: {exc}")
                            else:
                                st.warning("Please enter the 6-digit OTP.")
                        if b2.button("Cancel", use_container_width=True):
                            st.session_state.email_otp_pending = None
                            st.rerun()

                else:  # Recover Username
                    forgot_email = st.text_input("Registered Email", placeholder="you@example.com", key="forgot_user_email")
                    if st.button("Send Username to Email", use_container_width=True):
                        if forgot_email.strip():
                            with st.spinner("Sending username to your inbox..."):
                                try:
                                    resp = requests.post(
                                        f"{api_url}/auth/forgot-username",
                                        json={"email": forgot_email.strip()},
                                        timeout=15,
                                    )
                                    if resp.status_code == 200:
                                        st.success("If that email is registered, your username has been sent to your inbox.")
                                    else:
                                        st.error(resp.json().get("detail", "Could not send email."))
                                except requests.exceptions.ConnectionError:
                                    st.error("Backend server is offline.")
                                except Exception as exc:
                                    st.error(f"Request failed: {exc}")
                        else:
                            st.warning("Please enter your registered email.")
