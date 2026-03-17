import discord
from discord.ext import commands
import sqlite3
from utils.currency_api import get_kurs_rm_idr # <-- Import ini penting buat ngedit RM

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

    # 2. COMMAND: HAPUS BANYAK VOUCH SEKALIGUS
    @discord.slash_command(name="bulk_delete", description="[ADMIN ONLY] Hapus banyak vouch sekaligus")
    @discord.default_permissions(administrator=True)
    async def bulk_delete(self, ctx, ids: discord.Option(str, description="Contoh: 12, 15, 18 atau 12 15 18")):
        await ctx.defer()
        
        id_list = ids.replace(',', ' ').split()
        valid_ids = [int(i) for i in id_list if i.isdigit()]
                
        if not valid_ids:
            return await ctx.followup.send("Woi masukin ID yang bener! Cek ID-nya pake command /history.")
            
        conn = sqlite3.connect('vouch_system.db')
        c = conn.cursor()
        
        placeholders = ', '.join('?' * len(valid_ids))
        c.execute(f"DELETE FROM vouches WHERE id IN ({placeholders})", valid_ids)
        deleted_count = c.rowcount
        conn.commit()
        conn.close()
        
        await ctx.followup.send(f"🧹 Berhasil nyapu bersih **{deleted_count}** data vouch! (ID yang dihapus: {', '.join(map(str, valid_ids))})")

    # 3. COMMAND: RESET SEMUA VOUCH 1 USER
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

    # 4. COMMAND BARU: EDIT VOUCH
    @discord.slash_command(name="edit_vouch", description="[ADMIN ONLY] Revisi nominal atau testi vouch yang typo")
    @discord.default_permissions(administrator=True) # Tetep gembok buat Admin aja
    async def edit_vouch(
        self, 
        ctx, 
        vouch_id: int, 
        kurensi: discord.Option(str, choices=["IDR", "RM"]),
        nominal_raw: discord.Option(str, name="nominal_baru", description="Contoh: 150000, 1.100, atau 7.50"), 
        testi_baru: str
    ):
        await ctx.defer()

        # Cek dulu datanya ada kaga
        conn = sqlite3.connect('vouch_system.db')
        c = conn.cursor()
        c.execute("SELECT * FROM vouches WHERE id = ?", (vouch_id,))
        if not c.fetchone():
            conn.close()
            return await ctx.followup.send(f"Buset, Vouch ID `{vouch_id}` kaga ketemu! Mau ngedit angin lu?")

        # Jurus cuci angka (biar admin ngeditnya kaga keder)
        try:
            if kurensi == "IDR":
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
            conn.close()
            return await ctx.followup.send("Nominalnya ketik angka aja bos!")

        if nominal <= 0:
            conn.close()
            return await ctx.followup.send("Nominal mana ada yang minus/nol!")

        # Kalkulasi Ulang (Kalo ngedit jadi RM, tarik kurs terbaru)
        rate_rm = await get_kurs_rm_idr()
        nominal_fix_idr = nominal if kurensi == "IDR" else nominal * rate_rm

        # Eksekusi Jurus UPDATE SQL
        c.execute("UPDATE vouches SET nominal = ?, testimoni = ? WHERE id = ?", (nominal_fix_idr, testi_baru, vouch_id))
        conn.commit()
        conn.close()
        
        tampilan_nominal = f"Rp {nominal:,.0f}" if kurensi == "IDR" else f"RM {nominal:,.2f} (Rp {nominal_fix_idr:,.0f})"
        
        await ctx.followup.send(f"✏️ **Sukses Edit Vouch ID #{vouch_id}**\n**Nominal Diubah:** {tampilan_nominal}\n**Testi Diubah:** \"{testi_baru}\"")

def setup(bot):
    bot.add_cog(AdminSystem(bot))