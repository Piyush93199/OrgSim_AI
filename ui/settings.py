import streamlit as st
from model_config import installed_models, preferences, save_preferences, display_model
from config.agent_registry import ROLES, validate_registry

def render():
    st.title('Settings & Diagnostics')
    st.caption('Model selection and system diagnostics. Settings apply to new workflows.')
    st.write('**Active model:**', display_model())
    try:
        available = installed_models()
        pref = preferences()
        mode = st.radio("Model selection", ["auto", "manual"],
                        index=0 if pref.get("mode") == "auto" else 1)
        if available:
            preferred = pref.get("model")
            selected = st.selectbox("Preferred / fallback model", available,
                                    index=available.index(preferred) if preferred in available else 0)
            if st.button("Save model settings"):
                save_preferences(mode, selected)
                st.rerun()
        else:
            st.warning("No installed Ollama models.")
    except Exception as exc:
        st.warning("Model configuration unavailable: " + str(exc))
    st.write('**Inference provider:** Ollama')
    st.write('**Configured database:** orgsim')
    st.write('**Organizational agents:**',len(ROLES))
    if st.button('Check Agent Registry'):
        try: validate_registry(); st.success('Registry valid: 16 organizational roles')
        except Exception as exc: st.error(f'Registry error: {exc}')
    if st.button('Check Ollama'):
        try:
            from ollama import Client
            models=Client(timeout=5).list()
            st.success('Ollama server responded successfully')
            st.caption('Check model availability in your local Ollama installation.')
        except Exception as exc: st.error(f'Ollama unavailable: {type(exc).__name__}: {exc}')
    if st.button('Check PostgreSQL'):
        try:
            from database_explorer_service import metadata
            result=metadata('Main')
            st.success('Main database connected: ' + result['database'])
        except Exception as exc: st.error(f'Database unavailable: {type(exc).__name__}: {exc}')
    st.info('The application does not yet have a persistent workflow queue or persistent history.')
