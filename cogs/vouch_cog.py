import discord
from discord.ext import commands
import sqlite3
from utils.currency_api import get_kurs_rm_idr

class VouchSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # 1. COMMAND VOUCH
    @discord.slash_command(name="vouch", description="Kasih testimoni dan vouch buat seller joki")
    async def vouch(self, ctx, penerima: discord.User, currency: discord.Option(str, choices=["IDR", "RM"]), nominal_raw: discord.Option(str, name="nominal", description="Contoh: 150000, 1.100, atau 7.50"), testimoni: str, bukti: discord.Attachment = None):
        await ctx.defer() 

        try:
            if currency == "IDR":
                angka_bersih = nominal_raw.replace('.', '').replace(',', '')
                nominal = float(angka_bersih)
            else:
                angka_bersih = nominal_raw.replace(',', '.')
                parts = angka_bersih.split('.')
                
                if len(parts) == 1:
                    nominal = float(parts[0])
                else:
                    if len(parts[-1]) == 3:
                        nominal = float("".join(parts))
                    else:
                        nominal_depan = "".join(parts[:-1])
                        nominal = float(nominal_depan + "." + parts[-1])
        except ValueError:
            return await ctx.followup.send("Masukin angka aja bang!")

        if nominal <= 0:
            return await ctx.followup.send("Nominal kaga boleh nol!")

        rate_rm = await get_kurs_rm_idr()
        nominal_fix_idr = nominal if currency == "IDR" else nominal * rate_rm
        img_url = bukti.url if bukti else None

        conn = sqlite3.connect('vouch_system.db')
        c = conn.cursor()
        c.execute("INSERT INTO vouches (receiver_id, sender_id, nominal, testimoni, image_url) VALUES (?, ?, ?, ?, ?)", 
                  (str(penerima.id), str(ctx.author.id), nominal_fix_idr, testimoni, img_url))
        conn.commit()
        conn.close()
        
        tampilan_nominal = f"Rp {nominal:,.0f}" if currency == "IDR" else f"RM {nominal:,.2f} (Rp {nominal_fix_idr:,.0f})"
        
        embed = discord.Embed(title="✅ Vouch Berhasil Ditambah!", color=discord.Color.green())
        embed.add_field(name="Seller", value=penerima.mention, inline=True)
        embed.add_field(name="Buyer", value=ctx.author.mention, inline=True)
        embed.add_field(name="Total Transaksi", value=f"**{tampilan_nominal}**", inline=False)
        embed.add_field(name="Testimoni", value=f"\"{testimoni}\"", inline=False)
        if img_url: embed.set_image(url=img_url)
        
        await ctx.followup.send(embed=embed)

    # 2. COMMAND STATS
    @discord.slash_command(name="stats", description="Cek total vouch dan pendapatan user")
    async def stats(self, ctx, user: discord.User = None):
        await ctx.defer()
        target = user or ctx.author 
        
        conn = sqlite3.connect('vouch_system.db')
        c = conn.cursor()
        c.execute("SELECT COUNT(*), SUM(nominal) FROM vouches WHERE receiver_id = ?", (str(target.id),))
        data = c.fetchone()
        conn.close()

        total_vouch = data[0] or 0
        total_idr = data[1] or 0
        rate_rm = await get_kurs_rm_idr()
        total_rm = total_idr / rate_rm

        embed = discord.Embed(title=f"📊 Profil Stats: {target.name}", color=discord.Color.blue())
        embed.add_field(name="Total Vouch", value=f"{total_vouch} kali", inline=True)
        embed.add_field(name="Akumulasi Dana", value=f"**Rp {total_idr:,.0f}**\n*(~ RM {total_rm:,.2f})*", inline=True)
        embed.set_thumbnail(url=target.display_avatar.url)
        
        await ctx.followup.send(embed=embed)

    # 3. COMMAND LEADERBOARD
    @discord.slash_command(name="leaderboard", description="Peringkat top seller paling gacor")
    async def leaderboard(self, ctx):
        await ctx.defer()
        
        conn = sqlite3.connect('vouch_system.db')
        c = conn.cursor()
        c.execute('''SELECT receiver_id, COUNT(id) as jml_vouch, SUM(nominal) as total 
                     FROM vouches GROUP BY receiver_id ORDER BY total DESC LIMIT 10''')
        data = c.fetchall()
        conn.close()

        if not data:
            return await ctx.followup.send("Belum ada data vouch.")

        rate_rm = await get_kurs_rm_idr()
        embed = discord.Embed(title="🏆 Leaderboard Sultan Joki", color=discord.Color.gold())
        
        for rank, row in enumerate(data, 1):
            user_id, count, total_idr = row
            total_rm = total_idr / rate_rm
            embed.add_field(
                name=f"Rank #{rank}", 
                value=f"**Sultan:** <@{user_id}>\n**Vouch:** {count}x | **Total:** Rp {total_idr:,.0f} / RM {total_rm:,.1f}", 
                inline=False
            )
        await ctx.followup.send(embed=embed)

        # 4. COMMAND PORTOFOLIO / HISTORY
    @discord.slash_command(name="history", description="Intip 5 testi terakhir dari seller")
    async def history(self, ctx, user: discord.User = None):
        await ctx.defer()
        target = user or ctx.author 
        
        conn = sqlite3.connect('vouch_system.db')
        c = conn.cursor()
        # Jurus ambil 5 data terakhir
        c.execute("SELECT id, nominal, testimoni, image_url FROM vouches WHERE receiver_id = ? ORDER BY id DESC LIMIT 5", (str(target.id),))
        data = c.fetchall()
        conn.close()

        if not data:
            return await ctx.followup.send(f"Si {target.mention} belum punya testi anjir, kasian masih sepi orderan.")

        embed = discord.Embed(title=f"📜 Portofolio Testi: {target.name}", description="5 Review Paling Fresh", color=discord.Color.purple())
        
        for row in data:
            vouch_id, nominal_idr, testi, img = row
            # Tulis ID vouch-nya biar gampang kalau admin mau nge-delete
            isi_field = f"**Nominal:** Rp {nominal_idr:,.0f}\n**Testi:** \"{testi}\""
            if img:
                isi_field += "\n*(Ada gambar buktinya)*"
                
            embed.add_field(name=f"Vouch ID: #{vouch_id}", value=isi_field, inline=False)
            
        embed.set_thumbnail(url=target.display_avatar.url)
        await ctx.followup.send(embed=embed)

def setup(bot):
    bot.add_cog(VouchSystem(bot))