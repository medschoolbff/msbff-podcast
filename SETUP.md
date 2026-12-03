# Setting up Med School BFF Daily

You do this once, and it takes about an hour. After that, the show runs itself every night, and your only job is to tap **approve** on your phone.

## What happens every night

1. **8:17 PM Central:** GitHub runs the show for you. You don't need a computer on.
   - Claude picks tonight's topic. Monday to Saturday it takes the next topic from `data/topics.yaml`. Sunday is a "what's new in medicine" round-up built from medical news feeds.
   - Claude writes a Jess + Dr. Kim script that follows your rules.
   - A second Claude model fact-checks the script with web search against current guidelines and fixes anything wrong.
   - OpenAI gives Jess and Dr. Kim their voices. The episode gets your disclaimer at the end, captions, a YouTube video, and a 40 to 60 second vertical clip.
2. **About 15 minutes later:** you get a GitHub notification called **"Review: [episode title]"**. It contains:
   - links to listen to the audio, watch the video, and download the clip
   - the fact-check report and anything the checker wants you to look at
   - the full script
   - a ready-to-paste TikTok/IG caption
3. **You reply with one comment:**
   - `/approve` publishes the episode. It goes to the podcast feed (Spotify and Apple pick it up within a few hours) and to YouTube.
   - `/redo` plus your notes rewrites the same topic. Example: `/redo shorter intro, and mention the ADA guideline by name`.
   - `/reject` throws the episode away, and the topic goes back in line.

Nothing goes public until you approve it.

---

## Step 1: Make a GitHub account and put the show there

1. Go to **github.com** and sign up (free).
2. Download **GitHub Desktop** (desktop.github.com) and sign in.
3. In GitHub Desktop, choose **File → Add local repository**, then pick the unzipped `msbff-podcast` folder. When it asks, click **"create a repository"**, then **Publish repository**.
   - **Uncheck "Keep this code private".** The repo has to be public, because Spotify and Apple need to reach the audio files. Your API keys stay secret either way (step 2).
   - Use GitHub Desktop rather than dragging the folder onto the website. The site often skips the hidden `.github` folder, and that folder holds the nightly schedule.
4. Install the **GitHub app** on your phone and turn on notifications. That's where you'll approve episodes.

## Step 2: Add the two AI keys

You need one key from each company. Both charge per use (see "What it costs").

**Claude (Anthropic)** writes and fact-checks the scripts.
1. Go to **console.anthropic.com** and sign up.
2. Add a payment method, then set a **monthly spend limit** (start with $40).
3. Go to **API Keys → Create Key**, name it `podcast`, and copy it.

**OpenAI** does the voices.
1. Go to **platform.openai.com** and sign up.
2. Add billing, then set a **usage limit** (start with $15).
3. Go to **API keys → Create new secret key** and copy it.

**Put the keys in your repo:**
1. On github.com, open your `msbff-podcast` repo and go to **Settings → Secrets and variables → Actions → New repository secret**.
2. Add a secret named `ANTHROPIC_API_KEY` and paste the Claude key.
3. Add a secret named `OPENAI_API_KEY` and paste the OpenAI key.

Never paste these keys anywhere else, including in a file or a chat.

## Step 3: Put your email in the settings

1. On github.com, open `config.yaml` and click the ✏️ pencil.
2. Replace `YOUR_EMAIL@example.com` with your email. Apple and Spotify send a verification code there.
3. Click **Commit changes**.

## Step 4: Turn on your show's website and feed

1. In the repo, go to **Settings → Pages**.
2. Under **Source**, choose **Deploy from a branch**, then select branch **main** and folder **/docs**, and click **Save**.
3. About a minute later, your show page is live at:
   `https://YOUR-GITHUB-USERNAME.github.io/msbff-podcast/`
4. Your podcast feed (what Spotify and Apple read) is at:
   `https://YOUR-GITHUB-USERNAME.github.io/msbff-podcast/feed.xml`

## Step 5: Make your first episode now (don't wait for tonight)

1. Go to the **Actions** tab. If GitHub asks, click **"I understand my workflows, go ahead and enable them"**.
2. Click **Nightly draft → Run workflow → Run workflow**.
3. After about 15 minutes, a **Review** issue appears and your phone gets a notification.
4. Listen to it. If you like it, comment `/approve`. Within a minute, the issue gets a reply with links and your clip caption.

If anything fails, open the red ❌ run in the Actions tab. The last lines say what went wrong (see Troubleshooting below).

## Step 6: YouTube (optional)

Every episode is already saved as a video in the GitHub release, so you can always upload it to YouTube by hand. To have it upload automatically:

1. Go to **console.cloud.google.com** and create a project called `msbff-podcast`.
2. Go to **APIs & Services → Library**, search **YouTube Data API v3**, and click **Enable**.
3. Go to **OAuth consent screen**. Choose External, fill in the app name and your email, and add yourself as a **Test user**.
4. Go to **Credentials → Create credentials → OAuth client ID**, choose type **Web application**, and add the redirect URI `https://developers.google.com/oauthplayground`. Copy the **Client ID** and **Client secret**.
5. Go to **developers.google.com/oauthplayground** and click ⚙️:
   - Check **Use your own OAuth credentials** and paste the ID and secret.
   - On the left, type the scope `https://www.googleapis.com/auth/youtube.upload` and click **Authorize APIs**. Sign in with the Google account that owns your YouTube channel.
   - Click **Exchange authorization code for tokens** and copy the **Refresh token**.
6. Add three repo secrets: `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET` and `YOUTUBE_REFRESH_TOKEN`.

⚠️ **Heads-up from YouTube:** videos uploaded by a new, unverified Google project are locked to **private** until Google approves the project. To make them public automatically, submit the free **YouTube API audit** form (search "YouTube API Services audit and quota extension form"). Until then, open YouTube Studio and switch each video to Public yourself. It takes 10 seconds.

## Step 7: Get on Spotify and Apple Podcasts (once, after your first approved episode)

**Spotify**
1. Go to **creators.spotify.com** and sign up.
2. Choose **Add an existing podcast** (it may say "I already have a podcast").
3. Paste your `feed.xml` link and verify with the code sent to your email.

**Apple Podcasts**
1. Go to **podcastsconnect.apple.com**, click **＋ → New Show**, and choose **Add a show with an RSS feed**.
2. Paste the same link and submit. Apple reviews new shows, which usually takes a few days.

After that, every episode you approve shows up on both automatically.

## Step 8: TikTok and Instagram clips

Each approval reply includes a **clip link** and a **ready caption**. Download the clip on your phone, then post it to TikTok and Reels (about a minute). TikTok and Meta only allow automatic posting for approved business apps, so this part stays manual for now.

---

## Changing things later

| You want to… | Edit this |
|---|---|
| Add, remove or reorder topics | `data/topics.yaml` (one line per topic) |
| Change the news sources for Sunday | `data/feeds.yaml` |
| Change the show name, description, length or voices | `config.yaml` |
| Change how Jess and Dr. Kim talk, or add a new rule | `prompts/script.md` |
| Make the fact-checker stricter | `prompts/factcheck.md` |
| Change the time it runs | `.github/workflows/draft.yml`: the `cron` line is in UTC (8:17 PM Central = `17 2 * * *`) |
| Make an episode on a specific topic tonight | Actions → Nightly draft → Run workflow, and type the topic id (like `sepsis`) |
| Redo the cover art | `assets/cover.png` (3000×3000) |

You can edit any of these right on github.com with the ✏️ pencil.

## What it costs (estimate)

| | Per episode | Per month (30 episodes) |
|---|---|---|
| Claude: writing + fact-check with web search | ~$0.50–1.50 | ~$15–45 |
| OpenAI voices (~10 min of audio) | ~$0.15–0.30 | ~$5–10 |
| GitHub (running it, hosting the audio + website) | free | free |

These are estimates, and AI prices change. The spend limits from step 2 are your safety net. Check both dashboards after your first week.

## Troubleshooting

- **The run failed at "Write + voice + render".** Usually a missing or wrong API key, or a spend limit was hit. Check the secret names exactly match step 2 and that both accounts have billing set up.
- **No review issue showed up.** Open the Actions tab and look at the latest Nightly draft run.
- **`/approve` did nothing.** It has to be the first word of a new comment, from your own account, on an issue labeled `episode-review`.
- **Apple says the audio can't be reached.** Make sure the repo is public. If Apple still rejects it, the audio can move to Cloudflare R2. Ask Claude to "switch audio hosting to Cloudflare R2" using the notes in `CLAUDE.md`.
- **The voices sound off.** Change `voice` or `style` for each host in `config.yaml`. OpenAI voices include alloy, ash, ballad, coral, echo, fable, nova, onyx, sage and shimmer.

## Important

- **You are the final check.** The fact-checker catches a lot, but it's still AI, and the show carries your name. Listen before you approve, especially to any numbers and medication names.
- **Your employer.** Your hospital's conflict of interest policy asks you to disclose outside activities that earn money. If the show starts making money (ads, sponsors), disclose it to Compliance first.
- **AI disclosure.** The show description already says the hosts are AI-voiced, and YouTube uploads are marked as altered or synthetic content. Keep it that way. Spotify, Apple and YouTube all require it.
