import streamlit as st

count = 0
# if st.button("Add one"):
#     count += 1
# st.write("Count:", count)

if "count" not in st.session_state:
    st.session_state["count"] = 0
if st.button("Add one"):
    st.session_state["count"] += 1
st.write("Count:", st.session_state["count"])
