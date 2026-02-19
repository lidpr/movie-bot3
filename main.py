import discord
from discord import app_commands
from discord.ext import commands
import requests
import datetime
import json
import os
import traceback
from flask import Flask
from threading import Thread

# --- הגדרות ---
TMDB_API_KEY = '09c1c31542eb40c127e4fa2a7fff2fc5'
# 👇👇👇 שים לב! תדביק פה את הטוקן שלך! 👇👇👇
DISCORD_TOKEN = 'MTQ3MzY4NDE0NDgyMjE1NzM0NA.Gq_F4C.TtMe4oRqENC1783QpYpLjI4Y96OQPnFhfFwIsg' 

# רולים והגבלות
ROLE_UNLIMITED = 1473698798386806825 
ROLE_VIP = 1473821590889304236       
ROLE_MEMBER = 1473821627581202495    

# קבצי נתונים
USAGE_FILE = "usage.json"
WATCHLIST_FILE = "watchlist.json"

# ==========================================
# מערכת אתר מזויף כדי ש-Render לא יקרוס
# ==========================================
app = Flask(__name__)

@app.route('/')
def home():
    return "הבוט באוויר ועובד מעולה! 🚀"

def run():
    # Render נותן פורט אקראי, אנחנו חייבים להשתמש בו
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run)
    t.start()
# ==========================================

def load_data(file):
    if os.path.exists(file):
        try:
            with open(file, 'r', encoding='utf-8') as f: return json.load(f)
        except: return {}
    return {}

def save_data(file, data):
    try:
        with open(file, 'w', encoding='utf-8') as f: json.dump(data, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"Error saving file: {e}")

user_usage = load_data(USAGE_FILE)
watchlists = load_data(WATCHLIST_FILE)

class MovieBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=discord.Intents.default())

    async def setup_hook(self):
        await self.tree.sync()
        print(f"🚀 הבוט {self.user} מחובר! מערכת החייאה הופעלה בהצלחה.")

bot = MovieBot()

def check_limit(interaction: discord.Interaction):
    user_id = str(interaction.user.id)
    today = str(datetime.date.today())
    user_role_ids = [role.id for role in interaction.user.roles]
    
    limit = 0
    if ROLE_UNLIMITED in user_role_ids: limit = float('inf')
    elif ROLE_VIP in user_role_ids: limit = 30
    elif ROLE_MEMBER in user_role_ids: limit = 10
    
    if limit == float('inf'): return True, None
    
    if user_id not in user_usage:
        user_usage[user_id] = {'count': 0, 'date': today}
    elif user_usage.get(user_id, {}).get('date') != today:
        user_usage[user_id] = {'count': 0, 'date': today}
    
    if user_usage[user_id]['count'] >= limit: return False, limit
    return True, limit

def add_usage(user_id):
    user_id = str(user_id)
    if user_id not in user_usage:
         user_usage[user_id] = {'count': 0, 'date': str(datetime.date.today())}
    user_usage[user_id]['count'] += 1
    save_data(USAGE_FILE, user_usage)

# --- פקודת עזרה ---
@bot.tree.command(name="עזרה", description="מציג את רשימת הפקודות")
async def help_command(interaction: discord.Interaction):
    embed = discord.Embed(title="🤖 תפריט הפקודות", color=0xff00ff)
    commands_list = """
    🎬 **/סרט** - מחפש סרט ושולח קישורי צפייה (גלוי לכולם).
    📺 **/סדרה** - מחפש סדרה + עונה + פרק (נשלח בפרטי רק אליך).
    🔥 **/המלצה** - מראה לך מה חם עכשיו בקולנוע.
    📌 **/רשימה_הוספה** - שומר סרט שאתה רוצה לראות אחר כך ב"רשימת הצפייה" שלך.
    🍿 **/הרשימה_שלי** - מראה לך את כל מה ששמרת לעצמך.
    🧹 **/רשימה_ניקוי** - מוחק את הרשימה שלך.
    """
    embed.description = commands_list
    await interaction.response.send_message(embed=embed, ephemeral=True)

# --- פקודת סרט ---
@bot.tree.command(name="סרט", description="מחפש סרט ושולח קישורי צפייה (גלוי לכולם)")
async def movie(interaction: discord.Interaction, name: str):
    try:
        allowed, limit = check_limit(interaction)
        if not allowed:
            await interaction.response.send_message(f"✋ המגבלה היומית שלך הסתיימה ({limit}).", ephemeral=True)
            return

        await interaction.response.defer()
        
        url = f"https://api.themoviedb.org/3/search/movie?api_key={TMDB_API_KEY}&query={name}&language=he-IL"
        response = requests.get(url)
        data = response.json()

        if not data.get('results'):
            await interaction.followup.send(f"❌ לא מצאתי סרט בשם: **{name}**")
            return

        add_usage(interaction.user.id)
        item = data['results'][0]
        poster = f"https://image.tmdb.org/t/p/w500{item['poster_path']}" if item.get('poster_path') else None
        
        embed = discord.Embed(title=f"🎬 {item['title']}", description=item['overview'], color=0x3498db)
        if poster: embed.set_image(url=poster)
        
        view = discord.ui.View()
        view.add_item(discord.ui.Button(label="שרת 1 🍿", url=f"https://vidsrc.xyz/embed/movie/{item['id']}", style=discord.ButtonStyle.blurple))
        view.add_item(discord.ui.Button(label="שרת 2 📺", url=f"https://vidsrc.net/embed/movie/{item['id']}", style=discord.ButtonStyle.green))
        view.add_item(discord.ui.Button(label="שרת 3 💿", url=f"https://www.2embed.cc/embed/movie/{item['id']}", style=discord.ButtonStyle.gray))
        
        await interaction.followup.send(embed=embed, view=view)
    
    except Exception as e:
        error_msg = f"⚠️ **שגיאה טכנית:**\n`{str(e)}`"
        print(error_msg)
        await interaction.followup.send(error_msg, ephemeral=True)

# --- פקודת סדרה ---
@bot.tree.command(name="סדרה", description="מחפש סדרה + עונה + פרק (נשלח בפרטי רק אליך)")
async def tv(interaction: discord.Interaction, name: str, season: int, episode: int):
    try:
        allowed, limit = check_limit(interaction)
        if not allowed:
            await interaction.response.send_message(f"✋ המגבלה היומית שלך הסתיימה ({limit}).", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)
        
        url = f"https://api.themoviedb.org/3/search/tv?api_key={TMDB_API_KEY}&query={name}&language=he-IL"
        data = requests.get(url).json()

        if not data.get('results'):
            await interaction.followup.send("❌ לא מצאתי את הסדרה.")
            return

        add_usage(interaction.user.id)
        item = data['results'][0]
        poster = f"https://image.tmdb.org/t/p/w500{item['poster_path']}" if item.get('poster_path') else None

        embed = discord.Embed(title=f"📺 {item['name']} (עונה {season} פרק {episode})", description=item['overview'], color=0x9b59b6)
        if poster: embed.set_thumbnail(url=poster)
        
        view = discord.ui.View()
        view.add_item(discord.ui.Button(label="שרת 1 ▶️", url=f"https://vidsrc.xyz/embed/tv/{item['id']}/{season}/{episode}", style=discord.ButtonStyle.blurple))
        view.add_item(discord.ui.Button(label="שרת 2 📺", url=f"https://vidsrc.net/embed/tv/{item['id']}/{season}/{episode}", style=discord.ButtonStyle.green))
        view.add_item(discord.ui.Button(label="שרת 3 💿", url=f"https://www.2embed.cc/embed/tv/{item['id']}&s={season}&e={episode}", style=discord.ButtonStyle.gray))
        
        await interaction.followup.send(embed=embed, view=view)

    except Exception as e:
        error_msg = f"⚠️ **שגיאה טכנית בסדרה:**\n`{str(e)}`"
        print(error_msg)
        await interaction.followup.send(error_msg, ephemeral=True)

# --- שאר הפקודות ---
@bot.tree.command(name="המלצה", description="מראה לך מה חם עכשיו בקולנוע")
async def recommend(interaction: discord.Interaction):
    try:
        await interaction.response.defer()
        url = f"https://api.themoviedb.org/3/trending/movie/day?api_key={TMDB_API_KEY}&language=he-IL"
        data = requests.get(url).json()
        results = data.get('results', [])[:5]
        
        if results:
            top = results[0]
            embed = discord.Embed(title="🔥 חם בקולנוע", description=f"**הכי פופולרי:** {top['title']}", color=0xf1c40f)
            embed.set_image(url=f"https://image.tmdb.org/t/p/w500{top['poster_path']}")
            
            list_txt = ""
            for i, m in enumerate(results[1:], 2):
                list_txt += f"**{i}.** {m['title']} (⭐ {m.get('vote_average', 'N/A')})\n"
            embed.add_field(name="עוד ברשימה:", value=list_txt, inline=False)
            await interaction.followup.send(embed=embed)
    except Exception as e:
        await interaction.followup.send(f"שגיאה: {e}")

@bot.tree.command(name="רשימה_הוספה", description="שומר סרט שאתה רוצה לראות אחר כך ב\"רשימת הצפייה\" שלך.")
async def add_list(interaction: discord.Interaction, name: str):
    uid = str(interaction.user.id)
    if uid not in watchlists: watchlists[uid] = []
    watchlists[uid].append(name)
    save_data(WATCHLIST_FILE, watchlists)
    await interaction.response.send_message(f"✅ שמרתי את **{name}**!", ephemeral=True)

@bot.tree.command(name="הרשימה_שלי", description="מראה לך את כל מה ששמרת לעצמך.")
async def my_list(interaction: discord.Interaction):
    uid = str(interaction.user.id)
    items = watchlists.get(uid, [])
    if not items:
        await interaction.response.send_message("📭 הרשימה ריקה.", ephemeral=True)
    else:
        await interaction.response.send_message("🍿 **הרשימה שלך:**\n" + "\n".join([f"• {x}" for x in items]), ephemeral=True)

@bot.tree.command(name="רשימה_ניקוי", description="מוחק את הרשימה שלך.")
async def clear_list(interaction: discord.Interaction):
    watchlists[str(interaction.user.id)] = []
    save_data(WATCHLIST_FILE, watchlists)
    await interaction.response.send_message("🧹 הרשימה נוקתה.", ephemeral=True)

# הפעלת האתר המזויף והבוט יחד!
keep_alive()
bot.run(DISCORD_TOKEN)
