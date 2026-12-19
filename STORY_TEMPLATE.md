# StickMan Studio: Viral Short & Packaging Template

Reusable checklist for 18 to 35 second animated shorts designed for both `16:9` (X / YouTube) and `9:16` (TikTok / YouTube Shorts / Reels).

## 1. The 5-Beat Short Structure

1. **Hook (0.0s - 1.5s):** Immediate contrast, bold claim, or specific number. No slow intros.
2. **Setup / Escalation (1.5s - 6.0s):** Show the trend or problem fast. Change framing or add a badge/pill every 2 to 3 seconds.
3. **Conflict + Reaction Punch-Zoom (6.0s - 12.0s):** Peak chaos or humor beat. Trigger `punch_at` once in the scene JSON for a crisp zoom + micro-shake.
4. **Reveal / Practical Value (12.0s - 20.0s):** Deliver the real twist, workflow, or actionable tip using 1 to 3 word `LilitaOne` captions.
5. **Punchline / Cliffhanger (last 2-3s + End Card):** Crisp payoff or next-episode tease. No long goodbyes.

## 2. Production Rules

- **Zero baked-in text in artwork:** Generate clean illustrations and let `studio_kit.py` render all captions, badges, and pills crisply.
- **Chunky captions:** Keep each caption beat to 1 to 3 words. Vertical `9:16` captions sit automatically inside the safe zone above platform UI buttons.
- **Clean TTS numbers:** Spell out numbers and years in the `text` field (`"two hundred dollar"`) while keeping crisp numerals in `captions` (`"$200"`).
- **Visual QA:** Always inspect `--preview-only` PNGs before rendering final MP4 files.

## 3. Episode Packaging Checklist

- [ ] **Cover / Thumbnail:** Highest-contrast frame with clear facial expression.
- [ ] **Short Title (TikTok / Shorts / YouTube):** Under 60 characters, curiosity or contrast hook.
- [ ] **X Post Copy:** Under 280 characters, clean story hook, next-episode tease.
- [ ] **Pinned Comment:** Link to the repo, episode series list, or a question asking what to build next.
