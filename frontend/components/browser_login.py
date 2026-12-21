"""Browser login using the existing HttpOnly session endpoint."""
import json
import streamlit as st

from frontend.components.api import BROWSER_API_URL


def render_browser_login():
    endpoint = json.dumps(
        BROWSER_API_URL + "/api/auth/login/browser"
    ).replace("<", "\\u003c")

    html = """
    
    <style>
      :root {
        color-scheme: light;
        --bg: #F6F8FC;
        --input: #FFFFFF;
        --text: #203047;
        --border: #CBD5E1;
        --primary: #176F8E;
      }

      :root.dark {
        color-scheme: dark;
        --bg: #0F172A;
        --input: #1E293B;
        --text: #F1F5F9;
        --border: #334155;
        --primary: #0E7490;
      }

      html, body {
        margin: 0;
        background: var(--bg);
        color: var(--text);
        font-family: "DM Sans", system-ui, sans-serif;
      }

      form {
        box-sizing: border-box;
        padding: 16px;
        border: 1px solid var(--border);
        border-radius: 13px;
      }

      label {
        display: block;
        font-size: 14px;
        margin-bottom: 6px;
      }

      input, button {
        box-sizing: border-box;
        width: 100%;
        height: 40px;
        border-radius: 8px;
        font: inherit;
        font-size: 15px;
      }

      input {
        padding: 8px 12px;
        background: var(--input);
        color: var(--text);
        border: 1px solid var(--border);
        margin-bottom: 14px;
      }

      input:focus {
        outline: none;
        border-color: var(--primary);
        box-shadow: 0 0 0 1px var(--primary);
      }

      button {
        background: var(--primary);
        color: white;
        border: none;
        cursor: pointer;
        font-weight: 600;
      }

      button:hover { filter: brightness(1.1); }
      button:disabled { opacity: .6; }

      #message {
        font-size: 13px;
        line-height: 18px;
      }

      #message:not(:empty) {
        margin-top: 8px;
      }
    </style>


    <form id="login" method="post">
      <label for="username">Username</label>
      <input id="username" autocomplete="username"
             maxlength="64" required placeholder="Username">

      <label for="password">Password</label>
      <input id="password" type="password"
             autocomplete="current-password"
             maxlength="256" required placeholder="Password">

      <button id="submit" type="submit" disabled>Sign in</button>
      <div id="message" role="status"></div>
    </form>

    <script>
      const endpoint = __ENDPOINT__;
      function syncTheme() {
        try {
          const app = window.parent.document.querySelector(
            '[data-testid="stApp"]'
          );

          if (!app) return;

          const style = window.parent.getComputedStyle(app);
          const rgb = style.backgroundColor.match(/[0-9.]+/g);

          if (rgb && rgb.length >= 3) {
            const dark =
              Number(rgb[0]) * .299 +
              Number(rgb[1]) * .587 +
              Number(rgb[2]) * .114 < 128;

            document.documentElement.classList.toggle("dark", dark);
            document.documentElement.style.setProperty(
              "--bg", style.backgroundColor
            );
          }
        } catch (_) {}
      }

      syncTheme();
      const themeTimer = setInterval(syncTheme, 300);
      window.addEventListener("pagehide", () => {
        clearInterval(themeTimer);
      });

      const form = document.getElementById("login");
      const button = document.getElementById("submit");
      const message = document.getElementById("message");

      form.addEventListener("submit", async (event) => {
        event.preventDefault();
        button.disabled = true;
        message.textContent = "Signing in...";

        try {
          const target = new URL(endpoint);
          const page = window.parent.location;

          if (target.hostname !== page.hostname ||
              target.protocol !== page.protocol ||
              target.username || target.password ||
              (target.protocol !== "https:" &&
               !["localhost", "127.0.0.1"].includes(target.hostname))) {
            message.textContent = "Browser API configuration mismatch.";
            return;
          }

          const response = await fetch(endpoint, {
            method: "POST",
            credentials: "include",
            redirect: "error",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
              username: document.getElementById("username").value,
              password: document.getElementById("password").value
            })
          });

          if (response.ok) {
            message.textContent = "Signed in. Refreshing...";
            window.parent.location.reload();
          } else if (response.status === 401) {
            message.textContent = "Invalid username or password.";
          } else if (response.status === 429) {
            message.textContent = "Too many attempts. Try again later.";
          } else {
            message.textContent = "Sign-in unavailable.";
          }
        } catch (error) {
          message.textContent = "Unable to complete sign-in. Check the backend.";
        } finally {
          document.getElementById("password").value = "";
          button.disabled = false;
        }
      });

      button.disabled = false;
    </script>
    """

    st.iframe(html.replace("__ENDPOINT__", endpoint), height=265)
