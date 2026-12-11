import time
import requests
import streamlit as st


def render_auth_portal(api_url: str):
    """Renders the Authentication Portal allowing any user to Sign Up, Log In, or Recover credentials."""

    st.markdown("<h1 class='premium-header'>AtlasMind AI</h1>", unsafe_allow_html=True)
    st.markdown(
        "<p class='sub-header'>Create your own account or sign in with your credentials to access the Cognitive Platform.</p>",
        unsafe_allow_html=True,
    )

    _, col2, _ = st.columns([1, 2, 1])
    with col2:
        with st.container(border=True):
            tab1, tab2, tab3, tab4 = st.tabs(["Login", "Sign Up", "Forgot Password", "Forgot Username"])

            with tab1:
                username = st.text_input("Username", key="login_user")
                password = st.text_input("Password", type="password", key="login_pass")
                if st.button("Authenticate", use_container_width=True):
                    if not username.strip() or not password:
                        st.warning("Please enter both your username and password.")
                    else:
                        with st.spinner("Verifying credentials..."):
                            try:
                                response = requests.post(
                                    f"{api_url}/auth/login",
                                    data={"username": username.strip(), "password": password},
                                    timeout=10,
                                )
                                if response.status_code == 200:
                                    st.session_state.token = response.json().get("access_token")
                                    st.rerun()
                                else:
                                    st.error("Invalid username or password. New here? Switch to the 'Sign Up' tab.")
                            except requests.exceptions.ConnectionError:
                                st.error("System Offline: Backend server is not running. Start it with '.\\start_atlasmind.ps1'.")
                            except Exception as exc:
                                st.error(f"Connection Failed: {exc}")

            with tab2:
                st.caption("Anyone can register their own personal credentials below.")
                new_username = st.text_input("Choose Username", key="reg_user")
                new_email = st.text_input("Your Email", key="reg_email")
                new_role = st.selectbox(
                    "Role",
                    ["Standard User", "Researcher", "Analyst", "Admin"],
                    key="reg_role",
                )
                new_password = st.text_input("Choose Password", type="password", key="reg_pass")
                confirm_password = st.text_input("Confirm Password", type="password", key="reg_pass_confirm")

                if st.button("Create Account & Enter", use_container_width=True):
                    if not new_username.strip() or not new_email.strip() or not new_password:
                        st.warning("Please fill in username, email, and password.")
                    elif len(new_password) < 6:
                        st.warning("Password must be at least 6 characters long.")
                    elif new_password != confirm_password:
                        st.error("Passwords do not match.")
                    else:
                        with st.spinner("Creating your account..."):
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
                                    # Automatically sign the user in after registration
                                    login_resp = requests.post(
                                        f"{api_url}/auth/login",
                                        data={"username": new_username.strip(), "password": new_password},
                                        timeout=10,
                                    )
                                    if login_resp.status_code == 200:
                                        st.session_state.token = login_resp.json().get("access_token")
                                        st.success("Account created! Entering AtlasMind AI...")
                                        time.sleep(0.5)
                                        st.rerun()
                                    else:
                                        st.success("Account created successfully! Please switch to Login.")
                                else:
                                    detail = reg_resp.json().get("detail", reg_resp.text)
                                    st.error(f"Error: {detail}")
                            except requests.exceptions.ConnectionError:
                                st.error("System Offline: Backend server is not running.")
                            except Exception as exc:
                                st.error(f"Connection Failed: {exc}")

            with tab3:
                if "reset_code_sent_to" not in st.session_state:
                    st.session_state.reset_code_sent_to = None

                if not st.session_state.reset_code_sent_to:
                    reset_username = st.text_input("Username", key="reset_user")
                    reset_email = st.text_input("Email", key="reset_email")
                    if st.button("Send Reset Code", use_container_width=True):
                        if reset_username.strip() and reset_email.strip():
                            with st.spinner("Connecting to mail server..."):
                                try:
                                    response = requests.post(
                                        f"{api_url}/auth/forgot-password",
                                        json={"username": reset_username.strip(), "email": reset_email.strip()},
                                        timeout=15,
                                    )
                                    if response.status_code == 200:
                                        st.success(f"If the account matches, a reset code was sent to {reset_email}.")
                                        st.session_state.reset_code_sent_to = reset_email.strip()
                                        st.rerun()
                                    else:
                                        st.error(f"Error: {response.json().get('detail', 'Unknown error')}")
                                except requests.exceptions.ConnectionError:
                                    st.error("System Offline: Backend server is not running.")
                                except Exception as exc:
                                    st.error(f"Connection Failed: {exc}")
                        else:
                            st.warning("Please enter both your username and email.")
                else:
                    st.info(f"Reset code requested for {st.session_state.reset_code_sent_to}")
                    verification_code = st.text_input("Enter 6-Digit Reset Code")
                    reset_new_password = st.text_input("Enter New Password", type="password")

                    c1, c2 = st.columns(2)
                    if c1.button("Verify & Reset Password", use_container_width=True):
                        if verification_code.strip() and reset_new_password:
                            with st.spinner("Verifying reset code..."):
                                try:
                                    response = requests.post(
                                        f"{api_url}/auth/reset-password",
                                        json={
                                            "email": st.session_state.reset_code_sent_to,
                                            "code": verification_code.strip(),
                                            "new_password": reset_new_password,
                                        },
                                        timeout=10,
                                    )
                                    if response.status_code == 200:
                                        st.success("Password Reset Successfully! You can now log in.")
                                        st.session_state.reset_code_sent_to = None
                                        time.sleep(1)
                                        st.rerun()
                                    else:
                                        st.error(f"Error: {response.json().get('detail')}")
                                except requests.exceptions.ConnectionError:
                                    st.error("System Offline: Backend server is not running.")
                                except Exception as exc:
                                    st.error(f"Connection Failed: {exc}")
                        else:
                            st.warning("Please enter the code and your new password.")

                    if c2.button("Back", use_container_width=True):
                        st.session_state.reset_code_sent_to = None
                        st.rerun()

            with tab4:
                forgot_username_email = st.text_input("Registered Email", key="forgot_user_email")
                if st.button("Recover Username", use_container_width=True):
                    if forgot_username_email.strip():
                        with st.spinner("Searching registry..."):
                            try:
                                response = requests.post(
                                    f"{api_url}/auth/forgot-username",
                                    json={"email": forgot_username_email.strip()},
                                    timeout=15,
                                )
                                if response.status_code == 200:
                                    st.success("If the email is registered, your username has been sent to your inbox.")
                                else:
                                    st.error(f"Error: {response.json().get('detail', 'Unknown error')}")
                            except requests.exceptions.ConnectionError:
                                st.error("System Offline: Backend server is not running.")
                            except Exception as exc:
                                st.error(f"Connection Failed: {exc}")
                    else:
                        st.warning("Please enter your registered email.")
