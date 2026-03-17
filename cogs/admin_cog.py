import discord
from discord.ext import commands
import sqlite3

class AdminSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # 1. COMMAND: HAPUS 1 VOUCH
    @discord.slash_command(name="delete_vouch", description="[ADMIN ONLY] Hapus 1 data vouch")
    @discord.default_permissions(administrator=True)
    async def delete_vouch(self, ctx, vouch_id: int):
        await ctx.defer()
        
        conn = sqlite3.connect('vouch_system.db')
        c = conn.cursor()
        c.execute("SELECT * FROM vouches WHERE id = ?", (vouch_id,))
        if not c.fetchone():
            conn.close()
            return await ctx.followup.send(f"Waduh, data vouch dengan ID `{vouch_id}` kaga nemu di database!")
            
        c.execute("DELETE FROM vouches WHERE id = ?", (vouch_id,))
        conn.commit()
        conn.close()
        
        await ctx.followup.send(f"✅ Mantap! Vouch ID **#{vouch_id}** udah resmi dimusnahkan.")

    # 2. COMMAND BARU: HAPUS BANYAK VOUCH SEKALIGUS (BULK DELETE)
    @discord.slash_command(name="bulk_delete", description="[ADMIN ONLY] Hapus banyak vouch sekaligus")
    @discord.default_permissions(administrator=True)
    async def bulk_delete(self, ctx, ids: discord.Option(str, description="Contoh: 12, 15, 18 atau 12 15 18")):
        await ctx.defer()
        
        # Jurus cuci inputan: Ganti koma jadi spasi, terus pisahin
        id_list = ids.replace(',', ' ').split()
        
        # Saring biar yang masuk cuma angka murni
        valid_ids = [int(i) for i in id_list if i.isdigit()]
                
        if not valid_ids:
            return await ctx.followup.send("Woi masukin ID yang bener! Cek ID-nya pake command /history.")
            
        conn = sqlite3.connect('vouch_system.db')
        c = conn.cursor()
        
        # Eksekusi massal pake query IN (...)
        placeholders = ', '.join('?' * len(valid_ids))
        c.execute(f"DELETE FROM vouches WHERE id IN ({placeholders})", valid_ids)
        deleted_count = c.rowcount # Hitung berapa baris yang sukses dihapus
        conn.commit()
        conn.close()
        
        await ctx.followup.send(f"🧹 Berhasil nyapu bersih **{deleted_count}** data vouch! (ID yang dihapus: {', '.join(map(str, valid_ids))})")

    # 3. COMMAND BARU: RESET SEMUA VOUCH 1 USER (CLEAR ALL)
    @discord.slash_command(name="reset_vouch", description="[ADMIN ONLY] Rata kanan! Hapus SEMUA vouch milik 1 user")
    @discord.default_permissions(administrator=True)
    async def reset_vouch(self, ctx, target: discord.User):
        await ctx.defer()
        
        conn = sqlite3.connect('vouch_system.db')
        c = conn.cursor()
        c.execute("DELETE FROM vouches WHERE receiver_id = ?", (str(target.id),))
        deleted_count = c.rowcount
        conn.commit()
        conn.close()
        
        if deleted_count == 0:
            return await ctx.followup.send(f"Si {target.mention} emang kaga punya vouch ngab, mau direset apanya? wkwk")
            
        await ctx.followup.send(f"💥 DUAARR!! Berhasil ngereset **{deleted_count}** vouch milik {target.mention} sampe rata sama tanah.")

def setup(bot):
    bot.add_cog(AdminSystem(bot))