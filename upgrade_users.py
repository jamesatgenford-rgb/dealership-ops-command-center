import os

p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py")
t = open(p).read()

# 1. Add Change My Password inside every user's sidebar profile expander
old_save = """            set_setting("gemini_api_key", new_key)
            st.success("Saved!")
            st.rerun()"""

new_save = """            set_setting("gemini_api_key", new_key)
            st.success("Saved!")
            st.rerun()
        st.divider()
        st.markdown("**🔑 Change My Password**")
        new_pw1 = st.text_input("New Password", type="password", key="self_pw1")
        new_pw2 = st.text_input("Confirm New Password", type="password", key="self_pw2")
        if st.button("Update My Password", use_container_width=True):
            if not new_pw1.strip():
                st.error("Enter a new password.")
            elif new_pw1 != new_pw2:
                st.error("Passwords do not match.")
            else:
                conn = sqlite3.connect(DB_PATH)
                conn.execute("UPDATE users SET password_hash=? WHERE username=?", (hash_pw(new_pw1), CUR_USER))
                conn.commit()
                conn.close()
                st.success("✅ Password updated!")"""

t = t.replace(old_save, new_save, 1)

# 2. Add Admin Password Reset & Remove/Terminate User inside Creator Admin expander
old_admin_end = """                conn.commit()
                conn.close()
                st.success("Role updated!")
                st.rerun()"""

new_admin_end = """                conn.commit()
                conn.close()
                st.success("Role updated!")
                st.rerun()
            st.divider()
            st.markdown("**🔑 Reset Employee Password**")
            rst_pw = st.text_input("New Temp Password", type="password", key="adm_rst_pw")
            if st.button("Reset Password", use_container_width=True) and rst_pw.strip():
                conn = sqlite3.connect(DB_PATH)
                conn.execute("UPDATE users SET password_hash=? WHERE username=?", (hash_pw(rst_pw), u_map[pick_u]))
                conn.commit()
                conn.close()
                st.success("✅ Password reset!")
            st.divider()
            st.markdown("**🚫 Remove / Terminate Employee**")
            rem_candidates = {k: v for k, v in u_map.items() if v != "bryce"}
            if rem_candidates:
                rem_u = st.selectbox("Select User to Remove", list(rem_candidates.keys()), key="adm_rem_u")
                if st.button("🗑️ Permanently Remove User", use_container_width=True):
                    target_del = rem_candidates[rem_u]
                    conn = sqlite3.connect(DB_PATH)
                    conn.execute("DELETE FROM users WHERE username=?", (target_del,))
                    conn.execute("DELETE FROM pushed_pencils WHERE target_user=?", (target_del,))
                    conn.commit()
                    conn.close()
                    st.warning(f"Removed {rem_u} from the portal.")
                    st.rerun()"""

t = t.replace(old_admin_end, new_admin_end, 1)

open(p, "w").write(t)
print("✅ PASSWORD CHANGE & EMPLOYEE REMOVAL ADDED!")
