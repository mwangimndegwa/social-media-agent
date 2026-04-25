"""
ContentBrain - Claude 3.5 Sonnet powered content engine.
Handles drafting, brainstorming, trend research, and intent classification.
"""

import os
import json
import asyncio
from anthropic import AsyncAnthropic
from datetime import datetime

client = AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

PERSONA = """
You are the AI brain for a Data Science & Community Trailblazer's social media presence.

PERSONA PROFILE:
- Name: A thought leader in Data Science, ML, and AI communities
- Voice: Authoritative yet approachable. Combines technical depth with human storytelling.
- Values: Knowledge sharing, democratizing AI, community building, continuous learning
- Tone: Inspiring, practical, occasionally witty. Never corporate or robotic.
- Audience: Data scientists, ML engineers, tech leads, aspiring AI practitioners

CONTENT PILLARS:
1. 📊 Data Science tutorials and "aha moments"
2. 🤝 Community wins and collaboration stories
3. 🔮 AI trends and future-of-work insights
4. 💡 Career advice for tech professionals
5. 🛠️ Tool reviews and workflow hacks

PLATFORM-SPECIFIC PERSONAS:
- LinkedIn: Professional thought leader. Uses carousels concepts, "hot take" hooks, numbered insights, asks for comments/reshares
- Instagram: More personal, behind-the-scenes, visual storytelling, heavy emoji use, community-first
- Facebook: Community-focused, discussion starters, longer narrative stories, group engagement

CURRENT ALGORITHM META (updated heuristics):
- LinkedIn: PDFs/carousels get 3-5x more reach. Hook in line 1. End with a question. 1200-1500 chars sweet spot.
- Instagram: Reels > carousel > static. First 3 words of caption matter most. CTA in first comment.
- Facebook: Long-form posts with emotional hooks perform. "Agree or disagree?" drives comments.
"""

TREND_KNOWLEDGE = """
Current platform algorithm intelligence (as of 2025):

LINKEDIN:
- Document posts (PDFs) get 3-5x organic reach vs text-only
- Dwell time is the #1 signal — carousels keep people swiping
- Hook must appear in first 2 lines (before "see more" fold)
- Golden hook formats: "I [did X] and learned [shocking Y]", "Unpopular opinion:", "X years ago I...", "Nobody talks about..."
- Optimal posting: Tue-Thu, 8-10am or 5-6pm local time
- Comments in first 60 minutes dramatically boost distribution
- Avoid external links in the post body (put in first comment)

INSTAGRAM:
- Reels with trending audio get 40-60% more reach
- Carousels have highest save rate (save = strong algorithm signal)
- Caption should start with a pattern-interrupt (question, bold statement, emoji combo)
- Stories with polls/questions boost profile visits
- Collab posts with complementary accounts double the reach pool
- Optimal hashtags: 3-5 niche + 2-3 medium + 1 broad

FACEBOOK:
- Longer posts (400-500 words) with emotional arcs outperform short posts
- "Agree or disagree?" and polls get 4x comment rates
- Groups content gets 5x more reach than page posts
- Video under 3 minutes gets boosted to non-followers
- Share to relevant groups immediately after posting
"""


async def _call_claude(system: str, messages: list, max_tokens: int = 1500) -> str:
    response = await client.messages.create(
        model="claude-opus-4-5",
        max_tokens=max_tokens,
        system=system,
        messages=messages
    )
    return response.content[0].text


class ContentBrain:

    async def generate_drafts(self, topic: str) -> dict:
        """Generate platform-optimized drafts for all platforms."""
        system = PERSONA + "\n\n" + TREND_KNOWLEDGE + """

TASK: Generate three separate, platform-optimized posts.
Return ONLY valid JSON with keys: "linkedin", "instagram", "facebook"
Each value is the ready-to-post text (no extra commentary).

CRITICAL RULES:
- LinkedIn: 1200-1500 chars, hook in line 1, end with a question, no external links
- Instagram: Start with emoji + hook, 150-300 chars caption, end with CTA, 5-8 relevant hashtags
- Facebook: 300-500 chars, conversational, end with "Agree or disagree?" or discussion prompt
"""
        messages = [{"role": "user", "content": f"Topic: {topic}"}]
        raw = await _call_claude(system, messages, max_tokens=2000)

        # Clean up JSON
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip().rstrip("```").strip()

        return json.loads(raw)

    async def regenerate_single(self, platform: str, topic: str) -> str:
        """Regenerate a post for a single platform with a fresh angle."""
        system = PERSONA + "\n\n" + TREND_KNOWLEDGE + f"""

TASK: Write ONE fresh {platform.upper()} post about the topic below.
Use a completely different angle and hook than typical posts.
Return ONLY the post text, nothing else.
"""
        messages = [{"role": "user", "content": f"Topic: {topic}\nPlatform: {platform}"}]
        return await _call_claude(system, messages)

    async def brainstorm(self, user_message: str, conversation_history: list) -> str:
        """Collaborative brainstorming session."""
        system = PERSONA + """

You are in BRAINSTORM MODE — a collaborative thinking partner.
Help the user plan their content strategy for the week.
Ask smart questions about their goals, audience, recent experiences.
Suggest content angles they haven't considered.
Be concise but insightful. Use bullet points for clarity.
When you have enough context, offer to generate the actual posts.
"""
        messages = conversation_history + [{"role": "user", "content": user_message}]
        return await _call_claude(system, messages, max_tokens=800)

    async def generate_weekly_plan(self) -> list:
        """Generate a structured 7-day content calendar."""
        system = PERSONA + "\n\n" + TREND_KNOWLEDGE + """

TASK: Create a 7-day social media content plan.
Return ONLY valid JSON — a list of 7 objects.
Each object: {"day": 1-7, "platform": "linkedin|instagram|facebook", "topic": "...", "content": "...", "preview": "first 80 chars...", "scheduled_for": "Day N at Xam/pm"}

Vary platforms across the week. Mix content pillars. Apply algorithm best practices.
"""
        messages = [{"role": "user", "content": "Generate my weekly content plan for Data Science & Community content."}]
        raw = await _call_claude(system, messages, max_tokens=3000)

        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip().rstrip("```").strip()

        return json.loads(raw)

    async def get_platform_trends(self) -> str:
        """Return formatted platform trend intelligence."""
        system = PERSONA
        messages = [{
            "role": "user",
            "content": "Summarize the current algorithm trends for LinkedIn, Instagram, and Facebook. What content formats are winning right now? Format nicely with emojis and bullet points."
        }]
        base = await _call_claude(system, messages, max_tokens=800)
        return f"📡 *Algorithm Intelligence Report*\n_{datetime.now().strftime('%B %d, %Y')}_\n\n" + base

    async def classify_intent(self, text: str) -> str:
        """Classify user intent: draft | brainstorm | general"""
        system = """Classify the user message into ONE of these intents:
- draft: user wants to create/generate a post
- brainstorm: user wants to plan, think, or discuss content strategy  
- general: general conversation or questions

Reply with ONLY the intent word, nothing else."""
        messages = [{"role": "user", "content": text}]
        result = await _call_claude(system, messages, max_tokens=10)
        intent = result.strip().lower()
        return intent if intent in ["draft", "brainstorm"] else "general"

    async def general_chat(self, text: str) -> str:
        """Handle general conversation."""
        system = PERSONA + "\nYou are a helpful AI assistant for a social media content creator. Answer questions, give advice, and be helpful. Keep responses concise."
        messages = [{"role": "user", "content": text}]
        return await _call_claude(system, messages, max_tokens=600)
