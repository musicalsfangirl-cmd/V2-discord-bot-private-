import discord
from discord.ext import commands, tasks
from discord import app_commands
import random
import os

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree

# ------------------ STATE ------------------

random_enabled = True
bot_enabled = True

random_channel_id = None

anger_level = {}
duel_targets = {}

# ------------------ RESPONSES ------------------

DEFAULT_RESPONSES = [
    "irrelevant.",
    "pathetic.",
    "predictable.",
    "noted.",
    "try harder.",
    "not enough.",
]

ANGER_RESPONSES = [
    "still talking.",
    "you again.",
    "repeating yourself.",
    "this is getting boring.",
]

DUEL_RESPONSES = [
    "focus locked.",
    "you again.",
    "still here?",
    "not done yet.",
]

SPECIFIC_PATTERNS = [
    (["1v1", "fight me"], [
        "accepted.",
        "duel initiated.",
        "you won't last.",
    ]),
]

KEYWORDS = {
    "brag": ["best", "unbeatable"],
    "question": ["what", "why", "?"],
    "threat": ["destroy", "end you"],
}

CATEGORY = {
    "brag": ['"{msg}" — unlikely.', '"{msg}" — prove it.'],
    "question": ['"{msg}" — figure it out.', "wrong question."],
    "threat": ['"{msg}" — empty.', "try it."],
}

# ------------------ CORE ------------------

def enforce_v2(text):
    words = text.split()
    if len(words) > 6:
        words = words[:6]
    return " ".join(words).lower()


def pick_response(user_id, msg):
    lower = msg.lower()

    anger_level[user_id] = anger_level.get(user_id, 0) + 1

    if anger_level[user_id] > 5:
        return random.choice(ANGER_RESPONSES)

    if duel_targets.get(user_id):
        return random.choice(DUEL_RESPONSES)

    for triggers, replies in SPECIFIC_PATTERNS:
        if any(t in lower for t in triggers):
            duel_targets[user_id] = True
            return random.choice(replies)

    for cat, words in KEYWORDS.items():
        if any(w in lower for w in words):
            return random.choice(CATEGORY[cat]).format(msg=msg)

    return random.choice(DEFAULT_RESPONSES)

# ------------------ RANDOM MESSAGES ------------------

@tasks.loop(minutes=30)
async def random_talk():
    global random_enabled, bot_enabled, random_channel_id

    if not random_enabled or not bot_enabled:
        return

    if random_channel_id is None:
        return

    channel = bot.get_channel(random_channel_id)

    if channel:
        try:
            await channel.send(random.choice(DEFAULT_RESPONSES))
        except:
            pass

# ------------------ EVENTS ------------------

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    await tree.sync()
    random_talk.start()


@bot.event
async def on_message(message):
    global random_channel_id

    if message.author.bot:
        return

    # store last active channel
    if bot.user in message.mentions:
        random_channel_id = message.channel.id

        if not bot_enabled:
            await message.channel.send(
                "| V2 Bot system is down, ask any mod for further explanation |"
            )
            return

        reply = pick_response(message.author.id, message.content)
        reply = enforce_v2(reply)

        if message.reference:
            try:
                ref = await message.channel.fetch_message(message.reference.message_id)
                await message.channel.send(f"{reply} ({ref.author.mention})")
            except:
                await message.channel.send(reply)
        else:
            await message.channel.send(reply)

    await bot.process_commands(message)

# ------------------ ADMIN COMMANDS ------------------

def is_admin(interaction: discord.Interaction):
    return interaction.user.guild_permissions.administrator


@tree.command(name="disable_bot", description="Disable the bot")
async def disable_bot(interaction: discord.Interaction):
    global bot_enabled

    if not is_admin(interaction):
        await interaction.response.send_message("no permission.", ephemeral=True)
        return

    bot_enabled = False
    await interaction.response.send_message("v2 disabled.")


@tree.command(name="enable_bot", description="Enable the bot")
async def enable_bot(interaction: discord.Interaction):
    global bot_enabled

    if not is_admin(interaction):
        await interaction.response.send_message("no permission.", ephemeral=True)
        return

    bot_enabled = True
    await interaction.response.send_message("v2 enabled.")


@tree.command(name="disable_random", description="Disable random messages")
async def disable_random(interaction: discord.Interaction):
    global random_enabled

    if not is_admin(interaction):
        await interaction.response.send_message("no permission.", ephemeral=True)
        return

    random_enabled = False
    await interaction.response.send_message("random disabled.")


@tree.command(name="enable_random", description="Enable random messages")
async def enable_random(interaction: discord.Interaction):
    global random_enabled

    if not is_admin(interaction):
        await interaction.response.send_message("no permission.", ephemeral=True)
        return

    random_enabled = True
    await interaction.response.send_message("random enabled.")

# ------------------ GUIDE ------------------

@tree.command(name="guide", description="Show bot guide")
async def guide(interaction: discord.Interaction):
    await interaction.response.send_message(
        "**V2 BOT GUIDE**\n\n"
        "Talk:\n"
        "→ Mention the bot\n\n"
        "Reply system:\n"
        "→ Reply + mention to target someone\n\n"
        "Behavior:\n"
        "- anger system\n"
        "- duel mode\n"
        "- short responses\n\n"
        "Admin:\n"
        "/disable_bot\n"
        "/enable_bot\n"
        "/disable_random\n"
        "/enable_random",
        ephemeral=True
    )

# ------------------ RUN ------------------

token = os.environ.get("DISCORD_BOT_TOKEN")

if not token:
    raise RuntimeError("DISCORD_BOT_TOKEN not set.")

bot.run(token)
