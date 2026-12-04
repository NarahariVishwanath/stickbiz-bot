"""ONE-TIME, on your own PC: give the bot permission to upload to your YouTube channel.

    python bot/youtube_auth.py <client_id> <client_secret>
    python bot/youtube_auth.py <path to the downloaded client_secret_....json>

Opens Google's consent page in your browser (sign in with the channel's Google account and allow).
Then prints a REFRESH TOKEN. Save it as the GitHub secret YT_REFRESH_TOKEN (never paste it in chat).
Uses only the Python standard library.
"""
import http.server, json, sys, threading, urllib.parse, urllib.request, webbrowser

SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.force-ssl"


def main(cid, secret):
    got = {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            got["code"] = (q.get("code") or [""])[0]
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Done - you can close this tab and go back to the terminal.")

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    redirect = f"http://127.0.0.1:{srv.server_port}"
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(
        {"client_id": cid, "redirect_uri": redirect, "response_type": "code", "scope": SCOPES,
         "access_type": "offline", "prompt": "consent"})
    threading.Thread(target=srv.handle_request, daemon=True).start()
    print("Opening your browser for Google sign-in…\nIf it does not open, visit:\n" + url)
    webbrowser.open(url)
    while "code" not in got:
        pass
    data = urllib.parse.urlencode({"code": got["code"], "client_id": cid, "client_secret": secret,
                                   "redirect_uri": redirect, "grant_type": "authorization_code"}).encode()
    tok = json.loads(urllib.request.urlopen("https://oauth2.googleapis.com/token", data=data).read())
    rt = tok.get("refresh_token", "").strip()
    if not rt:
        sys.exit("Google sent no refresh token - run this again and click Allow on every screen.")
    copied = False
    try:                                   # Windows: put it on the clipboard so nothing is lost when copying
        import subprocess
        subprocess.run(["clip"], input=rt.encode("utf-8"), check=True)
        copied = True
    except Exception:
        pass
    print("\nYT_REFRESH_TOKEN (save as a GitHub secret, keep it private):\n")
    print(rt)
    print("\n" + ("It is ALREADY ON YOUR CLIPBOARD. " if copied else "") +
          "Now open https://github.com/NarahariVishwanath/stickbiz-bot/settings/secrets/actions/YT_REFRESH_TOKEN\n"
          "click into the Value box, press Ctrl+V, then 'Update secret'. The list should then say 'Updated now'.")


if __name__ == "__main__":
    from pathlib import Path
    args = sys.argv[1:]
    if not args:   # no argument: use the newest client_secret_*.json in Downloads
        found = sorted((p for p in (Path.home() / "Downloads").glob("client_secret*") if p.is_file()), key=lambda p: p.stat().st_mtime)
        if not found:
            sys.exit("No client_secret_....json in your Downloads folder. In Google Cloud -> Credentials, open your "
                     "Desktop OAuth client and click 'Download JSON', then run this again.")
        args = [str(found[-1])]
        print("Using", found[-1].name)
    if len(args) == 1:
        if not Path(args[0].strip('"')).is_file():
            sys.exit("Give either the downloaded .json file, or the Client ID and the Client secret.")
        # the "Download JSON" file from Google Cloud -> Credentials (no copy-paste mistakes)
        info = json.load(open(args[0].strip('"'), encoding="utf-8"))
        info = info.get("installed") or info.get("web") or info
        cid, secret = info["client_id"].strip(), info["client_secret"].strip()
    else:
        cid, secret = args[0].strip(), args[1].strip()
    if not cid.endswith(".apps.googleusercontent.com"):
        sys.exit("That does not look like a Client ID (it should end with .apps.googleusercontent.com). "
                 "Check you did not swap the ID and the secret.")
    if not secret.startswith("GOCSPX-"):
        print("Note: the client secret usually starts with GOCSPX- - double-check it if Google says invalid_client.")
    main(cid, secret)
