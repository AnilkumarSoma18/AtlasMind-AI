import streamlit as st
import requests
import time

def render_auth_portal(api_url: str):
    """Renders the professional V2 Authentication Portal."""
    
    st.markdown("<h1 class='premium-header'>AtlasMind AI</h1>", unsafe_allow_html=True)
    st.markdown("<p class='sub-header'>Please authenticate to access the Cognitive Platform.</p>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        
        tab1, tab2, tab3, tab4 = st.tabs(["Login", "Sign Up", "Forgot Password", "Forgot Username"])
        
        with tab1:
            username = st.text_input("Username", key="login_user")
            password = st.text_input("Password", type="password", key="login_pass")
            if st.button("Authenticate", use_container_width=True):
                with st.spinner("Verifying Neural Credentials..."):
                    try:
                        response = requests.post(f"{api_url}/auth/login", data={"username": username, "password": password})
                        if response.status_code == 200:
                            st.session_state.token = response.json().get("access_token")
                            st.rerun()
                        else:
                            st.error("Invalid credentials.")
                    except requests.exceptions.ConnectionError:
                        st.error("System Offline: The backend server is currently powered down. Please start the backend server to authenticate.")
                    except Exception as e:
                        st.error(f"Connection Failed: {e}")
                        
        with tab2:
            new_username = st.text_input("Username", key="reg_user")
            new_email = st.text_input("Email", key="reg_email")
            new_password = st.text_input("Password", type="password", key="reg_pass")
            if st.button("Initialize Account", use_container_width=True):
                with st.spinner("Provisioning Neural Access..."):
                    try:
                        response = requests.post(
                            f"{api_url}/auth/register", 
                            json={"username": new_username, "email": new_email, "password": new_password, "role": "Standard User"}
                        )
                        if response.status_code == 201:
                            st.success("Account created successfully! Please login.")
                        else:
                            st.error(f"Error: {response.json().get('detail')}")
                    except requests.exceptions.ConnectionError:
                        st.error("System Offline: The backend server is currently powered down. Please start the backend server to create an account.")
                    except Exception as e:
                        st.error(f"Connection Failed: {e}")
                        
        with tab3:
            if "reset_code_sent_to" not in st.session_state:
                st.session_state.reset_code_sent_to = None

            if not st.session_state.reset_code_sent_to:
                reset_username = st.text_input("Username", key="reset_user")
                reset_email = st.text_input("Email", key="reset_email")
                if st.button("Send Reset Link", use_container_width=True):
                    if reset_username and reset_email:
                        with st.spinner("Connecting to SMTP mail server..."):
                            try:
                                response = requests.post(
                                    f"{api_url}/auth/forgot-password",
                                    json={"username": reset_username, "email": reset_email}
                                )
                                if response.status_code == 200:
                                    st.success(f"A real password reset code has been sent to {reset_email}!")
                                    st.session_state.reset_code_sent_to = reset_email
                                    st.rerun()
                                else:
                                    st.error(f"Error: {response.json().get('detail', 'Unknown error')}")
                            except requests.exceptions.ConnectionError:
                                st.error("System Offline: The backend server is currently powered down.")
                            except Exception as e:
                                st.error(f"Connection Failed: {e}")
                    else:
                        st.warning("Please enter your username and email.")
            else:
                st.info(f"Reset code sent to {st.session_state.reset_code_sent_to}")
                verification_code = st.text_input("Enter 6-Digit Reset Code")
                new_password = st.text_input("Enter New Password", type="password")
                
                if st.button("Verify & Reset Password", use_container_width=True):
                    if verification_code and new_password:
                        with st.spinner("Cryptographically verifying code..."):
                            try:
                                response = requests.post(
                                    f"{api_url}/auth/reset-password",
                                    json={"email": st.session_state.reset_code_sent_to, "code": verification_code, "new_password": new_password}
                                )
                                if response.status_code == 200:
                                    st.success("Password Reset Successfully! You can now log in.")
                                    st.session_state.reset_code_sent_to = None
                                    time.sleep(2)
                                    st.rerun()
                                else:
                                    st.error(f"Error: {response.json().get('detail')}")
                            except requests.exceptions.ConnectionError:
                                st.error("System Offline: The backend server is currently powered down.")
                            except Exception as e:
                                st.error(f"Connection Failed: {e}")
                    else:
                        st.warning("Please enter the code and your new password.")
                        
        with tab4:
            forgot_username_email = st.text_input("Registered Email", key="forgot_user_email")
            if st.button("Recover Username", use_container_width=True):
                if forgot_username_email:
                    with st.spinner("Searching Neural Registry..."):
                        try:
                            response = requests.post(f"{api_url}/auth/forgot-username", json={"email": forgot_username_email})
                            if response.status_code == 200:
                                st.success("If the email is registered, your username has been sent to your inbox.")
                            else:
                                st.error(f"Error: {response.json().get('detail', 'Unknown error')}")
                        except requests.exceptions.ConnectionError:
                            st.error("System Offline: The backend server is currently powered down.")
                        except Exception as e:
                            st.error(f"Connection Failed: {e}")
                else:
                    st.warning("Please enter your registered email.")
                    
        st.markdown("</div>", unsafe_allow_html=True)
