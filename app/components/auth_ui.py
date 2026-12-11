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


def _enter_demo_account(api_url: str) -> tuple[bool, str]:
    demo_user = "demo_guest"
    demo_email = "demo_guest@atlasmind.local"
    demo_pass = "AtlasMindDemo2026!"
    try:
        requests.post(
            f"{api_url}/auth/register",
            json={
                "username": demo_user,
                "email": demo_email,
                "password": demo_pass,
                "role": "Researcher",
            },
            timeout=8,
        )
    except requests.exceptions.ConnectionError:
        return False, "Backend server is offline. Start it using '.\\start_atlasmind.ps1'."
    except Exception:
        pass
    return _login_with_credentials(api_url, demo_user, demo_pass)


def render_auth_portal(api_url: str):
    """Renders a structured split-screen Authentication Portal with Login, Sign Up, Demo Access, and Recovery."""

    health = _check_backend_health(api_url)
    backend_online = health.get("status") == "healthy"
    db_mode = health.get("database", "Offline")

    left_col, spacer_col, right_col = st.columns([1.15, 0.1, 1.0], vertical_alignment="center")

    # Left Column: Brand Identity & Platform Overview
    with left_col:
        st.markdown("<h1 class='premium-header'>🌌 AtlasMind AI</h1>", unsafe_allow_html=True)
        st.markdown(
            "<p class='sub-header'>Unified Multimodal Cognitive Intelligence Platform — combining Vision, RAG Language Memory, Speech, Knowledge Graphs, and Predictive Agents.</p>",
            unsafe_allow_html=True,
        )

        status_badge = f"🟢 System Online · DB: {db_mode}" if backend_online else "🔴 Backend Offline · Run start_atlasmind.ps1"
        st.caption(status_badge)
        st.write("")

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

        st.caption("🔒 Protected by Bcrypt Password Hashing · Stateless HS256 JWT Sessions · Async FastAPI")

    # Right Column: Ordered Auth Card
    with right_col:
        with st.container(border=True):
            st.subheader("Access Workspace")
            tab_login, tab_signup, tab_recover = st.tabs(
                ["🔑 Sign In", "✨ Create Account", "🛠️ Recover Access"]
            )

            # 1. SIGN IN (Primary first tab, proper form submission on Enter)
            with tab_login:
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

                st.divider()
                st.caption("Evaluating the platform or forgot your old test password?")
                if st.button("🚀 Instant Demo Access (Guest)", use_container_width=True):
                    with st.spinner("Launching demo session..."):
                        ok, err = _enter_demo_account(api_url)
                    if ok:
                        st.rerun()
                    else:
                        st.error(err)

            # 2. CREATE ACCOUNT (Anyone can register and enter immediately)
            with tab_signup:
                st.caption("Register your own personal credentials to get started.")
                new_username = st.text_input("Username", placeholder="e.g., anil_kumar", key="reg_user")
                new_email = st.text_input("Email Address", placeholder="you@example.com", key="reg_email")
                new_role = st.selectbox(
                    "Workspace Role",
                    ["Standard User", "Researcher", "Analyst", "Admin"],
                    key="reg_role",
                )
                new_password = st.text_input("Password (min 6 chars)", type="password", key="reg_pass")
                if new_password:
                    strength_val, strength_msg = _password_strength(new_password)
                    st.progress(strength_val, text=strength_msg)
                confirm_password = st.text_input("Confirm Password", type="password", key="reg_pass_confirm")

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
                                    ok, err = _login_with_credentials(api_url, new_username.strip(), new_password)
                                    if ok:
                                        st.success("Account created! Entering workspace...")
                                        time.sleep(0.4)
                                        st.rerun()
                                    else:
                                        st.success("Account created! Please sign in on the Sign In tab.")
                                else:
                                    detail = reg_resp.json().get("detail", reg_resp.text)
                                    st.error(f"Registration failed: {detail}")
                            except requests.exceptions.ConnectionError:
                                st.error("Backend server is offline. Start it using '.\\start_atlasmind.ps1'.")
                            except Exception as exc:
                                st.error(f"Connection failed: {exc}")

            # 3. ACCOUNT RECOVERY (Organized into Reset Password / Recover Username)
            with tab_recover:
                recovery_mode = st.radio(
                    "Recovery Option",
                    ["Reset Password", "Recover Username"],
                    horizontal=True,
                )

                if recovery_mode == "Reset Password":
                    if "reset_code_sent_to" not in st.session_state:
                        st.session_state.reset_code_sent_to = None

                    if not st.session_state.reset_code_sent_to:
                        reset_username = st.text_input("Username", key="reset_user")
                        reset_email = st.text_input("Registered Email", key="reset_email")
                        if st.button("Send 6-Digit Reset Code", use_container_width=True):
                            if reset_username.strip() and reset_email.strip():
                                with st.spinner("Sending verification email..."):
                                    try:
                                        resp = requests.post(
                                            f"{api_url}/auth/forgot-password",
                                            json={"username": reset_username.strip(), "email": reset_email.strip()},
                                            timeout=15,
                                        )
                                        if resp.status_code == 200:
                                            st.success(f"If the account matches, a reset code was sent to {reset_email}.")
                                            st.session_state.reset_code_sent_to = reset_email.strip()
                                            st.rerun()
                                        else:
                                            st.error(resp.json().get("detail", "Could not send reset email."))
                                    except requests.exceptions.ConnectionError:
                                        st.error("Backend server is offline.")
                                    except Exception as exc:
                                        st.error(f"Request failed: {exc}")
                            else:
                                st.warning("Please enter both your username and registered email.")
                    else:
                        st.info(f"Verification code requested for {st.session_state.reset_code_sent_to}")
                        verification_code = st.text_input("6-Digit Code")
                        reset_new_password = st.text_input("New Password (min 6 chars)", type="password")
                        b1, b2 = st.columns(2)
                        if b1.button("Verify & Reset", use_container_width=True):
                            if verification_code.strip() and len(reset_new_password) >= 6:
                                try:
                                    resp = requests.post(
                                        f"{api_url}/auth/reset-password",
                                        json={
                                            "email": st.session_state.reset_code_sent_to,
                                            "code": verification_code.strip(),
                                            "new_password": reset_new_password,
                                        },
                                        timeout=10,
                                    )
                                    if resp.status_code == 200:
                                        st.success("Password reset! You can now sign in.")
                                        st.session_state.reset_code_sent_to = None
                                        time.sleep(0.8)
                                        st.rerun()
                                    else:
                                        st.error(resp.json().get("detail", "Reset failed."))
                                except Exception as exc:
                                    st.error(f"Request failed: {exc}")
                            else:
                                st.warning("Enter the 6-digit code and a password of at least 6 characters.")
                        if b2.button("Back", use_container_width=True):
                            st.session_state.reset_code_sent_to = None
                            st.rerun()

                else:
                    forgot_email = st.text_input("Registered Email", key="forgot_user_email")
                    if st.button("Send Username to Email", use_container_width=True):
                        if forgot_email.strip():
                            with st.spinner("Checking account registry..."):
                                try:
                                    resp = requests.post(
                                        f"{api_url}/auth/forgot-username",
                                        json={"email": forgot_email.strip()},
                                        timeout=15,
                                    )
                                    if resp.status_code == 200:
                                        st.success("If the email is registered, your username has been sent.")
                                    else:
                                        st.error(resp.json().get("detail", "Could not send email."))
                                except requests.exceptions.ConnectionError:
                                    st.error("Backend server is offline.")
                                except Exception as exc:
                                    st.error(f"Request failed: {exc}")
                        else:
                            st.warning("Please enter your registered email.")

                st.caption(
                    "Note: Email recovery uses the Gmail SMTP settings configured inside '🔑 API Keys'. "
                    "You can also use 'Create Account' or 'Instant Demo Access' at any time."
                )
