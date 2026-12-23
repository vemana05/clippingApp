# Connecting TikTok (one-time setup)

When you click **Approve** on a clip, the Clipping App can send it to your
TikTok **inbox/drafts**. It never posts anything publicly by itself. You
open the TikTok app, tap the notification, add your caption and sound, and
post it yourself.

To make that work, TikTok needs you to register a (free) "app" on their
developer site. This takes about 15 minutes. You don't need to write any
code.

> TikTok's developer site changes its layout now and then. If a button
> isn't exactly where this guide says, look for the closest match.

---

## Step 1: Create a TikTok developer account

1. Go to **https://developers.tiktok.com** and click **Log in** (top right).
2. Log in with the **same TikTok account you post from**.
3. If it asks you to accept the developer terms or verify your email, do that.

## Step 2: Create an app

1. Click your profile icon (top right), then **Manage apps** (sometimes
   called "My apps").
2. Click **Connect an app** (or **Create app**).
3. Choose **Individual** if it asks whether this is for you or an
   organization.
4. Give it a name, for example `My Clipping App`. You're the only person
   who will see it.
5. Fill in the basic details it asks for:
   - **Description**: e.g. "Personal tool that uploads my own clips to my TikTok drafts."
   - **Category**: pick the closest match (e.g. *Entertainment* or *Video*).
   - **Platforms**: tick **Desktop** only. This matters, because Desktop is
     the option that allows the local address the app uses (Step 4).
   - **Terms of Service URL**, **Privacy Policy URL** and **Web/Desktop
     URL**: TikTok requires all three, even for a personal sandbox app, and
     each must be a public `https://` page. **A page is already made for
     you.** Paste this same link into all three fields:

     ```
     https://docs.google.com/document/d/1cFUNtiCuI3fFSylM-UAHc9_XMns-dYHSaiCDb3C2oDE/edit?usp=drivesdk
     ```

     It's a public Google Doc in your Drive ("Clipping App – Terms of
     Service & Privacy Policy") that covers both policies. Nobody reviews it
     unless you submit the app for production review.
   - **Watch out:** Web/Desktop URL is your app's "website", **not** the
     redirect URI. Don't put `http://127.0.0.1:5050/tiktok/callback/` there.
     That address goes in Login Kit later (Step 4).
   - **App icon**: any square image.

## Step 3: Add the two products

On your app's page, find **Products** (or **Add products**) and add:

1. **Login Kit**. This lets the Clipping App ask you to log in.
2. **Content Posting API**. This lets it send videos to your drafts.
   - If it asks about posting modes, turn on **Upload** (sometimes
     labelled "Upload to inbox" or "Share to TikTok drafts").
   - You do **not** need **Direct Post**. Leave it off.

## Step 4: Set the redirect URI

Under **Login Kit**, find **Redirect URI** (under Desktop). Enter exactly:

```
http://127.0.0.1:5050/tiktok/callback/
```

It has to match character for character: `http` not `https`, `127.0.0.1`
not `localhost`, and the trailing `/`. Click **Save** or **Apply**.

## Step 5: Add the scopes

Find **Scopes** (sometimes inside each product) and make sure these two
are added:

| Scope | Why |
|---|---|
| `user.info.basic` | Shows "Connected as *your name*" in the app |
| `video.upload` | Sends clips to your TikTok inbox/drafts |

You don't need `video.publish`. That one is for direct posting.

## Step 6: Use Sandbox mode (works right away, no review)

New apps can't be used by the public until TikTok reviews them. You don't
need the public. **Sandbox** mode lets *your own* account use the app
immediately:

1. On the app page, switch to (or create) the **Sandbox** version of your app.
2. Find **Target users** / **Sandbox users** and **add your own TikTok
   account**.
3. Make sure the Sandbox has the same products, scopes and redirect URI as
   Steps 3–5. Some versions of the site keep separate settings for Sandbox
   and Production.

Use the Sandbox's **Client key** and **Client secret** in Step 7.

> Optional: you can later click **Submit for review** to get a Production
> app. TikTok checks it against their guidelines. It's not needed for
> personal use with Sandbox.

## Step 7: Paste the keys into the Clipping App

1. On the app page (Sandbox), find **Client key** and **Client secret**.
   Click the copy icon next to each.

**Easiest:** paste both keys into your Claude Code chat and ask it to
"put these in .env and restart the app". It writes the file and restarts
the server, so you can skip to Step 8, item 3. (The secret then sits in
your chat history. If you'd rather avoid that, do it by hand below.)

**By hand:**

2. In the Clipping App folder, make a copy of the file **`.env.example`**
   and name the copy **`.env`**.
   - In Finder, files starting with a dot are hidden. Press
     **Cmd + Shift + .** to show them.
   - Or, in Terminal from the project folder: `cp .env.example .env`
3. Open `.env` in TextEdit and paste your values after the `=` signs:

   ```
   TIKTOK_CLIENT_KEY=paste-your-client-key-here
   TIKTOK_CLIENT_SECRET=paste-your-client-secret-here
   ```

   No spaces and no quotes. Save the file.
4. Keep `.env` private. It's already excluded from git, so it won't be
   uploaded anywhere.

## Step 8: Connect

1. Restart the web app, or start it if it isn't running:
   ```
   ./venv/bin/python webui/server.py
   ```
2. Open **http://127.0.0.1:5050**. Use exactly this address, not
   `localhost:5050`.
3. Go to the **Review** tab and click **Connect TikTok**.
4. TikTok opens and asks you to allow access. Click **Authorize** /
   **Continue**.
5. You're sent back to the app. The top-right badge should say
   **TikTok: your name**.

The login lasts about 6 months and refreshes itself automatically. If it
ever expires, click **Connect TikTok** again.

## Using it

- **Approve** a clip on the Review tab. It uploads, and the status goes
  *Uploading → Processing → In TikTok inbox*.
- Open TikTok on your phone. You'll get a notification ("Your video is
  ready to edit" or similar), and the video is in your inbox/drafts.
- TikTok doesn't allow apps to set the caption in this mode, so click
  **Copy caption** on the clip first, then paste it in TikTok.
- TikTok limits this to about **5 pending uploads per 24 hours**. If you hit
  the limit you'll see `spam_risk_too_many_pending_share`. Post or delete
  some drafts, or wait a day.

## Troubleshooting

| What you see | What to do |
|---|---|
| "TikTok not connected - add TIKTOK_CLIENT_KEY…" | `.env` is missing or the keys are blank. Redo Step 7 and restart the app. |
| TikTok says the **redirect_uri** is invalid | The address in Step 4 doesn't match exactly. Check `http`, `127.0.0.1`, `:5050` and the trailing `/`. |
| TikTok says the app isn't available / you aren't authorized | Your account isn't a Sandbox target user (Step 6), or you used the Production keys instead of the Sandbox keys. |
| `scope_not_authorized` | `video.upload` isn't added to the app (Step 5), or you connected before adding it. Click Connect TikTok again. |
| "Login session expired" after authorizing | You took more than 15 minutes, or restarted the app midway. Click Connect TikTok again. |
| Upload failed: `duration_check_failed`, `picture_size_check_failed`, … | TikTok rejected that particular video. Check the clip plays normally. |
| Using a different port or address | Set `TIKTOK_REDIRECT_URI=` in `.env` to the new address, and register the same address in Step 4. |

## More than one TikTok account

You can connect several accounts (for example one for rankings videos and
one for story videos) and choose which one each video goes to.

1. If your app is in **Sandbox** mode, add the new account as a **Target
   user** on developers.tiktok.com first (same place as Step 6).
2. On tiktok.com, log into the new account (or open the app in a private
   browser window and log in there). TikTok connects whichever account the
   browser is logged into.
3. In the app's **Review** tab, click **Add another account**.

Each place you send from has a **Post to** dropdown: "Post approved clips
to" on the Review tab, and "Post to" above the finished videos on the
Rankings tab. Each one remembers your last pick. The 5-drafts-a-day limit
counts separately for each account.
